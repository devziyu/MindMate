"""
代码审查智能体

类似 Claude Code 的代码审查功能，分析代码质量、安全性、性能等问题。
"""
from typing import Dict, Any, List, Optional, TypedDict
from datetime import datetime
from pathlib import Path
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType
from config.settings import settings


class CodeIssue(TypedDict):
    """代码问题"""
    line: int
    column: int
    severity: str
    category: str
    message: str
    suggestion: Optional[str]
    code_snippet: str


class CodeAnalysisState(TypedDict):
    """代码分析状态"""
    target_path: str
    options: Dict[str, Any]
    files_processed: int
    total_files: int
    results: List[Dict[str, Any]]
    start_time: str
    end_time: Optional[str]
    status: str
    error: Optional[str]


class CodeReviewerAgent(BaseAgent):
    """
    代码审查智能体

    功能：
    - 分析代码质量问题
    - 检测安全漏洞
    - 识别性能问题
    - 提供改进建议
    """

    def __init__(
        self,
        agent_id: str = "code_reviewer",
        name: str = "代码审查智能体",
        description: str = "分析代码质量、安全性和性能问题"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建代码审查工作流"""
        workflow = StateGraph(CodeAnalysisState)

        workflow.add_node("scan_files", self._scan_files_node)
        workflow.add_node("analyze_code", self._analyze_code_node)
        workflow.add_node("generate_report", self._generate_report_node)

        workflow.set_entry_point("scan_files")
        workflow.add_edge("scan_files", "analyze_code")
        workflow.add_edge("analyze_code", "generate_report")
        workflow.add_edge("generate_report", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "target_path": "",
            "options": {},
            "files_processed": 0,
            "total_files": 0,
            "results": [],
            "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": None,
            "status": "idle",
            "error": None
        }

    async def _scan_files_node(self, state: CodeAnalysisState) -> CodeAnalysisState:
        """扫描目标路径下的代码文件"""
        target_path = Path(state.get("target_path", ""))

        if not target_path.exists():
            state["error"] = f"Path not found: {target_path}"
            state["status"] = "error"
            return state

        # 支持的代码文件扩展名
        code_extensions = {'.py', '.js', '.ts', '.java', '.cpp', '.c', '.go', '.rs'}

        # 收集所有代码文件
        code_files = []
        if target_path.is_file():
            if target_path.suffix in code_extensions:
                code_files.append(target_path)
        else:
            code_files = [
                f for f in target_path.rglob('*')
                if f.suffix in code_extensions
            ]

        state["total_files"] = len(code_files)
        state["files_to_process"] = [str(f) for f in code_files]
        state["status"] = "scanning"

        print(f"Found {len(code_files)} code files")
        return state

    async def _analyze_code_node(self, state: CodeAnalysisState) -> CodeAnalysisState:
        """分析代码文件"""
        files_to_process = state.get("files_to_process", [])
        results = []

        for i, file_path in enumerate(files_to_process, 1):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                issues = self._basic_code_analysis(content)

                result: CodeReviewResult = {
                    "file_path": file_path,
                    "total_issues": len(issues),
                    "issues": issues,
                    "metrics": {
                        "lines": len(content.split('\n')),
                        "functions": content.count('def '),
                        "classes": content.count('class ')
                    },
                    "summary": f"Found {len(issues)} issues",
                    "review_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }

                results.append(result)
                print(f"[{i}/{len(files_to_process)}] {file_path}: {len(issues)} issues")

            except Exception as e:
                print(f"Failed to analyze {file_path}: {e}")

        state["results"] = results
        state["files_processed"] = len(files_to_process)
        state["status"] = "analyzed"
        return state

    def _basic_code_analysis(self, content: str) -> List[CodeIssue]:
        """基础代码规则分析"""
        issues = []
        lines = content.split('\n')

        for i, line in enumerate(lines, 1):
            stripped = line.strip()

            # 过长的行
            if len(line) > 100:
                issues.append({
                    "line": i,
                    "column": 100,
                    "severity": "info",
                    "category": "style",
                    "message": "Line too long",
                    "suggestion": "Consider splitting this line",
                    "code_snippet": line[:50] + "..."
                })

            # TODO 注释
            if 'TODO' in stripped or 'FIXME' in stripped:
                issues.append({
                    "line": i,
                    "column": stripped.find('TODO') if 'TODO' in stripped else stripped.find('FIXME'),
                    "severity": "info",
                    "category": "best_practice",
                    "message": "Unfinished task",
                    "suggestion": "Please address or track this TODO",
                    "code_snippet": stripped
                })

            # 安全检查
            if 'eval(' in stripped or 'exec(' in stripped:
                issues.append({
                    "line": i,
                    "column": stripped.find('eval(') if 'eval(' in stripped else stripped.find('exec('),
                    "severity": "error",
                    "category": "security",
                    "message": "eval/exec may cause code injection",
                    "suggestion": "Avoid using eval/exec",
                    "code_snippet": stripped
                })

            # print 语句
            if stripped.startswith('print(') and 'debug' not in stripped.lower():
                issues.append({
                    "line": i,
                    "column": 0,
                    "severity": "info",
                    "category": "best_practice",
                    "message": "Using print for debugging",
                    "suggestion": "Consider using logging module",
                    "code_snippet": stripped
                })

        return issues

    async def _generate_report_node(self, state: CodeAnalysisState) -> CodeAnalysisState:
        """生成审查报告"""
        results = state.get("results", [])

        total_issues = sum(r["total_issues"] for r in results)

        # 按严重程度统计
        severity_counts = {"critical": 0, "error": 0, "warning": 0, "info": 0}
        for result in results:
            for issue in result["issues"]:
                severity = issue.get("severity", "info")
                if severity in severity_counts:
                    severity_counts[severity] += 1

        state["summary"] = {
            "total_files": len(results),
            "total_issues": total_issues,
            "severity_breakdown": severity_counts
        }

        state["status"] = "success"
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        print(f"\nReview complete!")
        print(f"Files: {len(results)}")
        print(f"Total issues: {total_issues}")
        print(f"Severity: {severity_counts}")

        return state

    async def review(self, target_path: str, options: Dict = None) -> Dict[str, Any]:
        """执行代码审查"""
        input_data = {
            "target_path": target_path,
            "options": options or {}
        }

        print("=" * 50)
        print(f"{self.name}")
        print("=" * 50)
        print(f"Target: {target_path}")
        print("-" * 50)

        result = await self.execute(input_data)

        return result
