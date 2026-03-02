"""
Audit Logger Agent

审计日志器智能体，整合审计日志和权限检查功能。
支持通过 operation 参数选择具体操作。
"""
import json
import logging
from typing import Any, Dict, List, Optional
from pathlib import Path
from datetime import datetime
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI

from agents.core.base import BaseAgent, AgentType, workflow_node
from config.settings import settings

logger = logging.getLogger(__name__)


class AuditLoggerAgent(BaseAgent):
    """
    审计日志器智能体

    功能：
    - 审计日志记录
    - 权限检查和验证
    - 操作审计追踪
    - 合规性报告生成

    支持的操作 (operation):
    - log_action: 记录审计日志
    - check_permission: 检查权限
    - generate_report: 生成审计报告
    - full_audit: 完整审计流程
    """

    def __init__(self):
        super().__init__(
            agent_id="audit_logger",
            name="Audit Logger",
            description="审计日志器，负责审计日志和权限检查",
            agent_type=AgentType.CUSTOM,
            version="1.0.0"
        )

        self.llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            temperature=0.3
        )

        # 默认权限定义
        self.default_permissions = {
            "read": ["admin", "user", "guest"],
            "write": ["admin", "user"],
            "delete": ["admin"],
            "admin": ["admin"]
        }

        # 默认角色定义
        self.default_roles = {
            "admin": {
                "name": "管理员",
                "level": 100,
                "permissions": ["read", "write", "delete", "admin"]
            },
            "user": {
                "name": "用户",
                "level": 50,
                "permissions": ["read", "write"]
            },
            "guest": {
                "name": "访客",
                "level": 10,
                "permissions": ["read"]
            }
        }

    def build_graph(self):
        """构建工作流图"""
        from langgraph.graph import StateGraph, END

        workflow = StateGraph(dict)

        # 权限检查节点
        workflow.add_node("check_permission", self._check_permission_node)
        # 记录日志节点
        workflow.add_node("log_action", self._log_action_node)
        # 分析日志节点
        workflow.add_node("analyze_logs", self._analyze_logs_node)
        # 生成报告节点
        workflow.add_node("generate_report", self._generate_report_node)

        # 设置条件路由
        workflow.set_entry_point("check_permission")

        workflow.add_conditional_edges(
            "check_permission",
            self._route_after_check,
            {
                "to_log": "log_action",
                "end": END
            }
        )

        workflow.add_conditional_edges(
            "log_action",
            self._route_after_log,
            {
                "to_analyze": "analyze_logs",
                "end": END
            }
        )

        workflow.add_conditional_edges(
            "analyze_logs",
            self._route_after_analyze,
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
            "operation": "full_audit",
            "action": "",
            "user": "",
            "role": "",
            "resource": "",
            "permission_required": "",
            "log_file": "",
            "permission_check": {},
            "audit_log": {},
            "log_analysis": {},
            "audit_report": {},
            "statistics": {},
            "errors": []
        }

    def _route_after_check(self, state: Dict[str, Any]) -> str:
        """权限检查后的路由"""
        operation = state.get("operation", "full_audit")
        if operation == "check_permission":
            return "end"
        return "to_log"

    def _route_after_log(self, state: Dict[str, Any]) -> str:
        """记录日志后的路由"""
        operation = state.get("operation", "full_audit")
        if operation == "log_action":
            return "end"
        return "to_analyze"

    def _route_after_analyze(self, state: Dict[str, Any]) -> str:
        """分析日志后的路由"""
        operation = state.get("operation", "full_audit")
        if operation in ["full_audit", "generate_report"]:
            return "to_report"
        return "end"

    @workflow_node("check_permission")
    async def _check_permission_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """权限检查节点"""
        logger.info("开始权限检查")

        user = state.get("user", "")
        role = state.get("role", "guest")
        permission_required = state.get("permission_required", "")
        resource = state.get("resource", "")

        # 获取角色配置
        role_config = self.default_roles.get(role, self.default_roles["guest"])
        role_permissions = role_config.get("permissions", [])

        # 检查权限
        has_permission = permission_required in role_permissions

        check_result = {
            "user": user,
            "role": role,
            "permission_required": permission_required,
            "resource": resource,
            "has_permission": has_permission,
            "role_level": role_config.get("level", 0),
            "available_permissions": role_permissions,
            "timestamp": datetime.now().isoformat(),
            "denied_reason": None if has_permission else f"角色 '{role}' 缺少权限 '{permission_required}'"
        }

        logger.info(f"权限检查完成: {user} - {permission_required} - {'通过' if has_permission else '拒绝'}")

        return {
            **state,
            "permission_check": check_result,
            "statistics": {
                **state.get("statistics", {}),
                "permission_checked": True,
                "permission_granted": has_permission
            }
        }

    @workflow_node("log_action")
    async def _log_action_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """记录日志节点"""
        logger.info("开始记录审计日志")

        action = state.get("action", "")
        user = state.get("user", "")
        resource = state.get("resource", "")
        permission_check = state.get("permission_check", {})
        log_file = state.get("log_file", "audit.log")

        # 创建审计日志条目
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "user": user,
            "role": state.get("role", ""),
            "resource": resource,
            "permission_required": state.get("permission_required", ""),
            "permission_granted": permission_check.get("has_permission", True),
            "status": "success" if permission_check.get("has_permission", True) else "denied",
            "ip_address": state.get("ip_address", "unknown"),
            "user_agent": state.get("user_agent", "unknown"),
            "metadata": state.get("metadata", {})
        }

        # 写入日志文件
        try:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)

            with open(log_path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')

            logger.info(f"审计日志已写入: {log_file}")

        except Exception as e:
            logger.error(f"写入日志文件失败: {e}")
            log_entry["write_error"] = str(e)

        return {
            **state,
            "audit_log": log_entry,
            "statistics": {
                **state.get("statistics", {}),
                "log_written": True,
                "log_file": log_file
            }
        }

    @workflow_node("analyze_logs")
    async def _analyze_logs_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """分析日志节点"""
        logger.info("开始分析审计日志")

        log_file = state.get("log_file", "audit.log")

        try:
            log_path = Path(log_file)

            if not log_path.exists():
                return {
                    **state,
                    "log_analysis": {
                        "status": "no_logs",
                        "message": "日志文件不存在"
                    }
                }

            # 读取并分析日志
            logs = []
            with open(log_path, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        log_entry = json.loads(line.strip())
                        logs.append(log_entry)
                    except json.JSONDecodeError:
                        continue

            # 统计分析
            analysis = {
                "total_entries": len(logs),
                "successful_actions": len([l for l in logs if l.get("status") == "success"]),
                "denied_actions": len([l for l in logs if l.get("status") == "denied"]),
                "unique_users": len(set(l.get("user", "") for l in logs)),
                "actions_by_type": {},
                "actions_by_user": {},
                "recent_activity": logs[-10:] if len(logs) > 10 else logs
            }

            # 按操作类型统计
            for log in logs:
                action = log.get("action", "unknown")
                user = log.get("user", "unknown")

                analysis["actions_by_type"][action] = analysis["actions_by_type"].get(action, 0) + 1

                if user not in analysis["actions_by_user"]:
                    analysis["actions_by_user"][user] = {"total": 0, "success": 0, "denied": 0}

                analysis["actions_by_user"][user]["total"] += 1
                if log.get("status") == "success":
                    analysis["actions_by_user"][user]["success"] += 1
                else:
                    analysis["actions_by_user"][user]["denied"] += 1

            logger.info(f"日志分析完成: {analysis['total_entries']} 条记录")

            return {
                **state,
                "log_analysis": analysis,
                "statistics": {
                    **state.get("statistics", {}),
                    "logs_analyzed": len(logs)
                }
            }

        except Exception as e:
            logger.error(f"日志分析失败: {e}")
            return {
                **state,
                "log_analysis": {"status": "failed", "error": str(e)},
                "errors": [str(e)]
            }

    @workflow_node("generate_report")
    async def _generate_report_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """生成报告节点"""
        logger.info("生成审计报告")

        permission_check = state.get("permission_check", {})
        audit_log = state.get("audit_log", {})
        log_analysis = state.get("log_analysis", {})
        statistics = state.get("statistics", {})

        # 使用LLM生成合规性分析
        compliance_prompt = ChatPromptTemplate.from_messages([
            ("system", "你是合规性分析专家。分析审计日志并生成合规性报告。返回JSON：{\"compliance_score\": 0-100, \"risks\": [\"风险1\"], \"recommendations\": [\"建议1\"]}"),
            ("user", "统计数据：{stats}\n分析结果：{analysis}")
        ])

        try:
            chain = compliance_prompt | self.llm | JsonOutputParser()
            compliance = await chain.ainvoke({
                "stats": str(statistics),
                "analysis": str(log_analysis)
            })
        except Exception as e:
            logger.error(f"LLM合规性分析失败: {e}")
            compliance = {
                "compliance_score": 75,
                "risks": [],
                "recommendations": ["定期审查审计日志"]
            }

        report = {
            "report_type": "audit_report",
            "timestamp": datetime.now().isoformat(),
            "permission_check": {
                "summary": {
                    "user": permission_check.get("user", ""),
                    "role": permission_check.get("role", ""),
                    "granted": permission_check.get("has_permission", False)
                },
                "details": permission_check
            },
            "log_analysis": {
                "summary": {
                    "total_logs": log_analysis.get("total_entries", 0),
                    "success_rate": (
                        log_analysis.get("successful_actions", 0) / max(log_analysis.get("total_entries", 1), 1) * 100
                        if log_analysis.get("total_entries", 0) > 0 else 0
                    ),
                    "denied_count": log_analysis.get("denied_actions", 0),
                    "unique_users": log_analysis.get("unique_users", 0)
                },
                "details": log_analysis
            },
            "compliance": compliance,
            "recommendations": compliance.get("recommendations", []),
            "statistics": statistics
        }

        logger.info("审计报告生成完成")

        return {
            **state,
            "audit_report": report
        }

    def add_permission_rule(self, role: str, permission: str) -> None:
        """添加权限规则"""
        if role in self.default_roles:
            if permission not in self.default_roles[role]["permissions"]:
                self.default_roles[role]["permissions"].append(permission)
                logger.info(f"为角色 {role} 添加权限 {permission}")
        else:
            logger.warning(f"角色 {role} 不存在")

    def add_role(self, role_name: str, level: int, permissions: List[str]) -> None:
        """添加新角色"""
        self.default_roles[role_name] = {
            "name": role_name,
            "level": level,
            "permissions": permissions
        }
        logger.info(f"添加新角色: {role_name}")

    async def execute(self, input_data: Dict[str, Any], config=None) -> Dict[str, Any]:
        """执行智能体"""
        operation = input_data.get("operation", "full_audit")
        logger.info(f"执行 Audit Logger，操作: {operation}")
        return await super().execute(input_data, config)
