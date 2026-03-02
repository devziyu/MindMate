"""
Security Scanner Agent

安全扫描器智能体，整合密钥扫描、漏洞扫描和输入验证功能。
支持通过 operation 参数选择具体操作。
"""
import re
import logging
from typing import Any, Dict, List, Optional, Pattern
from pathlib import Path
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI

from agents.core.base import BaseAgent, AgentType, workflow_node
from config.settings import settings

logger = logging.getLogger(__name__)


class SecurityScannerAgent(BaseAgent):
    """
    安全扫描器智能体

    功能：
    - 密钥和敏感信息扫描
    - 安全漏洞检测
    - 输入验证和清理

    支持的操作 (operation):
    - scan_secrets: 密钥扫描
    - scan_vulnerabilities: 漏洞扫描
    - validate_input: 输入验证
    - full_scan: 完整扫描
    """

    def __init__(self):
        super().__init__(
            agent_id="security_scanner",
            name="Security Scanner",
            description="安全扫描器，负责密钥扫描、漏洞检测和输入验证",
            agent_type=AgentType.CUSTOM,
            version="1.0.0"
        )

        self.llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            temperature=0.3
        )

        # 密钥扫描模式
        self.secret_patterns = {
            "aws_access_key": re.compile(r'(?:A3T[A-Z0-9]|AKIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}'),
            "aws_secret_key": re.compile(r'[A-Za-z0-9/+=]{40}'),
            "github_token": re.compile(r'ghp_[a-zA-Z0-9]{36}'),
            "github_oauth": re.compile(r'gho_[a-zA-Z0-9]{36}'),
            "slack_token": re.compile(r'xox[pbar]-[a-zA-Z0-9-]{33,150}'),
            "stripe_api_key": re.compile(r'sk_live_[a-zA-Z0-9]{24,150}'),
            "private_key": re.compile(r'-----BEGIN [A-Z]+ PRIVATE KEY-----'),
            "api_key_generic": re.compile(r'(?i)(api[_-]?key|apikey)["\'\s]*[:=]["\'\s]*[a-zA-Z0-9_\-]{20,}'),
            "password": re.compile(r'(?i)(password|passwd|pwd)["\'\s]*[:=]["\'\s]*[^\s\'"]{8,}'),
            "jwt": re.compile(r'eyJ[a-zA-Z0-9_-]*\.eyJ[a-zA-Z0-9_-]*\.[a-zA-Z0-9_-]*'),
            "database_url": re.compile(r'(?:postgres|mysql|mongodb)://[^\s\'"<>]+:[^\s\'"<>]+@[^\s\'"<>]+'),
        }

        # 常见漏洞模式
        self.vulnerability_patterns = {
            "sql_injection": re.compile(r'(?:SELECT|INSERT|UPDATE|DELETE|DROP).*\+.*WHERE', re.IGNORECASE),
            "xss": re.compile(r'<script[^>]*>.*?</script>|javascript:|on\w+\s*=', re.IGNORECASE),
            "command_injection": re.compile(r';\s*(?:rm|del|cat|wget|curl|nc)\s|`.*`|\$\(.*\)', re.IGNORECASE),
            "path_traversal": re.compile(r'\.\./|\.\.\|', re.IGNORECASE),
            "insecure_deserialization": re.compile(r'pickle\.loads|marshal\.loads|shelve\.open', re.IGNORECASE),
            "hardcoded_secret": re.compile(r'(?:password|secret|key)\s*=\s*["\'][^"\']{8,}["\']', re.IGNORECASE),
            "weak_crypto": re.compile(r'md5\(|sha1\(|rc4\(|des_', re.IGNORECASE),
            "eval_usage": re.compile(r'eval\s*\(|exec\s*\(', re.IGNORECASE),
        }

    def build_graph(self):
        """构建工作流图"""
        from langgraph.graph import StateGraph, END

        workflow = StateGraph(dict)

        # 密钥扫描节点
        workflow.add_node("scan_secrets", self._scan_secrets_node)
        # 漏洞扫描节点
        workflow.add_node("scan_vulnerabilities", self._scan_vulnerabilities_node)
        # 输入验证节点
        workflow.add_node("validate_input", self._validate_input_node)
        # 生成报告节点
        workflow.add_node("generate_report", self._generate_report_node)

        # 设置条件路由
        workflow.set_entry_point("scan_secrets")

        workflow.add_conditional_edges(
            "scan_secrets",
            self._route_after_secrets,
            {
                "to_vuln": "scan_vulnerabilities",
                "to_validation": "validate_input",
                "to_report": "generate_report",
                "end": END
            }
        )

        workflow.add_conditional_edges(
            "scan_vulnerabilities",
            self._route_after_vuln,
            {
                "to_validation": "validate_input",
                "to_report": "generate_report",
                "end": END
            }
        )

        workflow.add_conditional_edges(
            "validate_input",
            self._route_after_validation,
            {
                "to_report": "generate_report",
                "end": END
            }
        )

        workflow.add_edge("generate_report", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        """获取初始状态"""
        return {
            "operation": "full_scan",
            "scan_path": "",
            "input_data": {},
            "validation_rules": {},
            "secret_findings": [],
            "vulnerability_findings": [],
            "validation_results": {},
            "security_report": {},
            "statistics": {},
            "errors": []
        }

    def _route_after_secrets(self, state: Dict[str, Any]) -> str:
        """密钥扫描后的路由"""
        operation = state.get("operation", "full_scan")
        if operation == "scan_secrets":
            return "end"
        elif operation == "validate_input":
            return "to_validation"
        elif operation == "full_scan":
            return "to_vuln"
        return "to_vuln"

    def _route_after_vuln(self, state: Dict[str, Any]) -> str:
        """漏洞扫描后的路由"""
        operation = state.get("operation", "full_scan")
        if operation == "scan_vulnerabilities":
            return "end"
        elif operation == "validate_input":
            return "to_validation"
        return "to_report"

    def _route_after_validation(self, state: Dict[str, Any]) -> str:
        """输入验证后的路由"""
        operation = state.get("operation", "full_scan")
        if operation == "validate_input":
            return "end"
        return "to_report"

    @workflow_node("scan_secrets")
    async def _scan_secrets_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """密钥扫描节点"""
        logger.info("开始密钥扫描")

        scan_path = state.get("scan_path", "")
        findings = []

        if not scan_path:
            # 扫描输入数据中的密钥
            input_data = state.get("input_data", {})
            findings = self._scan_data_for_secrets(input_data)
        else:
            # 扫描文件系统
            path = Path(scan_path)
            if path.exists():
                findings = await self._scan_files_for_secrets(path)

        logger.info(f"密钥扫描完成: 发现 {len(findings)} 个问题")

        return {
            **state,
            "secret_findings": findings,
            "statistics": {
                **state.get("statistics", {}),
                "secret_findings_count": len(findings)
            }
        }

    @workflow_node("scan_vulnerabilities")
    async def _scan_vulnerabilities_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """漏洞扫描节点"""
        logger.info("开始漏洞扫描")

        scan_path = state.get("scan_path", "")
        findings = []

        if scan_path:
            path = Path(scan_path)
            if path.exists():
                findings = await self._scan_files_for_vulnerabilities(path)
        else:
            # 使用LLM分析输入数据中的潜在漏洞
            input_data = state.get("input_data", {})
            findings = await self._analyze_with_llm(input_data, "vulnerability")

        logger.info(f"漏洞扫描完成: 发现 {len(findings)} 个问题")

        return {
            **state,
            "vulnerability_findings": findings,
            "statistics": {
                **state.get("statistics", {}),
                "vulnerability_findings_count": len(findings)
            }
        }

    @workflow_node("validate_input")
    async def _validate_input_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """输入验证节点"""
        logger.info("开始输入验证")

        input_data = state.get("input_data", {})
        validation_rules = state.get("validation_rules", {})
        results = {}

        try:
            # 使用LLM进行智能验证
            validate_prompt = ChatPromptTemplate.from_messages([
                ("system", "你是安全验证专家。验证输入数据的安全性。返回JSON：{\"is_valid\": true/false, \"sanitized_data\": {}, \"issues\": [\"问题\"], \"severity\": \"low/medium/high/critical\"}"),
                ("user", "输入数据：{data}\n验证规则：{rules}")
            ])

            chain = validate_prompt | self.llm | JsonOutputParser()
            validation = await chain.ainvoke({
                "data": str(input_data)[:1000],
                "rules": str(validation_rules)
            })

            results = {
                "is_valid": validation.get("is_valid", True),
                "sanitized_data": input_data,  # 简化处理，实际应该清理数据
                "issues": validation.get("issues", []),
                "severity": validation.get("severity", "low"),
                "timestamp": str(__import__('datetime').datetime.now())
            }

            logger.info(f"输入验证完成: {'通过' if results['is_valid'] else '失败'}")

            return {
                **state,
                "validation_results": results,
                "statistics": {
                    **state.get("statistics", {}),
                    "input_validated": True,
                    "validation_severity": results["severity"]
                }
            }

        except Exception as e:
            logger.error(f"输入验证失败: {e}")
            return {
                **state,
                "validation_results": {"status": "failed", "error": str(e)},
                "errors": [str(e)]
            }

    @workflow_node("generate_report")
    async def _generate_report_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """生成报告节点"""
        logger.info("生成安全扫描报告")

        secret_findings = state.get("secret_findings", [])
        vuln_findings = state.get("vulnerability_findings", [])
        validation_results = state.get("validation_results", {})
        statistics = state.get("statistics", {})

        # 计算严重程度
        critical_count = len([f for f in secret_findings if f.get("severity") == "critical"])
        high_count = len([f for f in secret_findings if f.get("severity") == "high"])
        medium_count = len([f for f in secret_findings if f.get("severity") == "medium"])

        report = {
            "scan_type": "security_scan",
            "timestamp": str(__import__('datetime').datetime.now()),
            "summary": {
                "total_issues": len(secret_findings) + len(vuln_findings),
                "secret_findings": len(secret_findings),
                "vulnerability_findings": len(vuln_findings),
                "severity": {
                    "critical": critical_count,
                    "high": high_count,
                    "medium": medium_count,
                    "low": len(secret_findings) - critical_count - high_count - medium_count
                }
            },
            "findings": {
                "secrets": secret_findings[:20],  # 限制数量
                "vulnerabilities": vuln_findings[:20]
            },
            "validation": validation_results,
            "statistics": statistics,
            "recommendations": self._generate_recommendations(critical_count, high_count, medium_count)
        }

        logger.info(f"报告生成完成: {report['summary']['total_issues']} 个问题")

        return {
            **state,
            "security_report": report
        }

    def _scan_data_for_secrets(self, data: Any) -> List[Dict[str, Any]]:
        """扫描数据中的密钥"""
        findings = []
        data_str = str(data)

        for pattern_name, pattern in self.secret_patterns.items():
            matches = pattern.finditer(data_str)
            for match in matches:
                severity = "critical" if pattern_name in ["aws_secret_key", "private_key", "github_token"] else "high"
                findings.append({
                    "type": "secret",
                    "pattern": pattern_name,
                    "matched_text": match.group()[:50],
                    "severity": severity,
                    "location": "input_data"
                })

        return findings

    async def _scan_files_for_secrets(self, path: Path) -> List[Dict[str, Any]]:
        """扫描文件中的密钥"""
        findings = []
        exclude_dirs = {'.git', '__pycache__', 'node_modules', '.venv', 'venv', 'dist', 'build'}
        extensions = {'.py', '.js', '.ts', '.java', '.go', '.rs', '.env', '.config', '.yml', '.yaml', '.json', '.txt'}

        files = []
        if path.is_file():
            files = [path]
        elif path.is_dir():
            for file_path in path.rglob('*'):
                if file_path.is_file() and file_path.suffix in extensions:
                    if not any(excluded in file_path.parts for excluded in exclude_dirs):
                        files.append(file_path)

        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()

                for line_num, line in enumerate(lines, 1):
                    for pattern_name, pattern in self.secret_patterns.items():
                        if pattern.search(line):
                            severity = "critical" if pattern_name in ["aws_secret_key", "private_key"] else "high"
                            findings.append({
                                "type": "secret",
                                "pattern": pattern_name,
                                "file": str(file_path),
                                "line": line_num,
                                "context": line.strip()[:100],
                                "severity": severity
                            })
            except Exception as e:
                logger.error(f"扫描文件失败 {file_path}: {e}")

        return findings

    async def _scan_files_for_vulnerabilities(self, path: Path) -> List[Dict[str, Any]]:
        """扫描文件中的漏洞"""
        findings = []
        extensions = {'.py', '.js', '.ts', '.java', '.go', '.rs'}

        if path.is_file() and path.suffix in extensions:
            files = [path]
        elif path.is_dir():
            files = [f for f in path.rglob('*') if f.is_file() and f.suffix in extensions]
        else:
            return findings

        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()

                for line_num, line in enumerate(lines, 1):
                    for vuln_name, pattern in self.vulnerability_patterns.items():
                        if pattern.search(line):
                            severity = "high" if vuln_name in ["sql_injection", "xss", "command_injection"] else "medium"
                            findings.append({
                                "type": "vulnerability",
                                "pattern": vuln_name,
                                "file": str(file_path),
                                "line": line_num,
                                "context": line.strip()[:100],
                                "severity": severity
                            })
            except Exception as e:
                logger.error(f"扫描漏洞失败 {file_path}: {e}")

        return findings

    async def _analyze_with_llm(self, data: Any, analysis_type: str) -> List[Dict[str, Any]]:
        """使用LLM分析数据"""
        try:
            analyze_prompt = ChatPromptTemplate.from_messages([
                ("system", f"你是安全分析专家。识别{analysis_type}问题。返回JSON：{{\"issues\": [{{\"type\": \"类型\", \"description\": \"描述\", \"severity\": \"严重程度\"}}]}}"),
                ("user", "数据：{data}")
            ])

            chain = analyze_prompt | self.llm | JsonOutputParser()
            result = await chain.ainvoke({"data": str(data)[:1000]})

            return result.get("issues", [])
        except Exception as e:
            logger.error(f"LLM分析失败: {e}")
            return []

    def _generate_recommendations(self, critical: int, high: int, medium: int) -> List[str]:
        """生成修复建议"""
        recommendations = []

        if critical > 0:
            recommendations.append("关键安全问题：立即撤销泄露的密钥并重新生成")
            recommendations.append("将敏感信息移至环境变量或密钥管理服务")

        if high > 0:
            recommendations.append("高风险漏洞：立即修复SQL注入和XSS漏洞")
            recommendations.append("使用参数化查询和输入验证")

        if medium > 0:
            recommendations.append("中风险问题：审查加密算法使用，避免弱加密")
            recommendations.append("移除硬编码密钥，使用安全的配置管理")

        if not recommendations:
            recommendations.append("未发现明显安全问题，建议定期扫描")

        return recommendations

    async def execute(self, input_data: Dict[str, Any], config=None) -> Dict[str, Any]:
        """执行智能体"""
        operation = input_data.get("operation", "full_scan")
        logger.info(f"执行 Security Scanner，操作: {operation}")
        return await super().execute(input_data, config)
