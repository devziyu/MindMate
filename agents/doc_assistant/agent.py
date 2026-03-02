"""
文档助手智能体实现

提供报告生成、笔记整理和会议调度功能。
"""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from pathlib import Path
from enum import Enum
import json
import re

from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType, workflow_node


class ReportType(Enum):
    """报告类型"""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    PROJECT = "project"
    MEETING = "meeting"


class DocAssistantState(Dict[str, Any]):
    """文档助手状态类型"""
    operation: str
    data: Dict[str, Any]
    storage_path: str
    status: str
    steps_completed: List[str]
    error: Optional[str]
    result: Optional[Dict[str, Any]]
    start_time: str
    end_time: Optional[str]


class DocAssistantAgent(BaseAgent):
    """
    文档助手智能体

    功能：
    - operation=generate_report: 生成各类报告（日报、周报、月报、项目报告）
    - operation=organize_notes: 整理笔记
    - operation=search_notes: 搜索笔记
    - operation=schedule_meeting: 调度会议
    - operation=list_meetings: 列出会议
    - operation=meeting_notes: 生成会议纪要
    - operation=summary: 生成摘要
    """

    def __init__(
        self,
        agent_id: str = "doc_assistant",
        name: str = "文档助手",
        description: str = "报告生成、笔记整理和会议调度"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )
        self.storage_path = Path("data/doc_assistant")
        self.storage_path.mkdir(parents=True, exist_ok=True)

    def build_graph(self) -> StateGraph:
        """构建文档助手工作流"""
        workflow = StateGraph(DocAssistantState)

        workflow.add_node("validate", self._validate_node)
        workflow.add_node("load_data", self._load_data_node)
        workflow.add_node("execute_operation", self._execute_operation_node)
        workflow.add_node("save_result", self._save_result_node)
        workflow.add_node("handle_error", self._handle_error_node)

        workflow.set_entry_point("validate")

        workflow.add_conditional_edges(
            "validate",
            self._should_proceed,
            {
                "proceed": "load_data",
                "error": "handle_error"
            }
        )

        workflow.add_conditional_edges(
            "load_data",
            self._should_execute,
            {
                "execute": "execute_operation",
                "error": "handle_error"
            }
        )

        workflow.add_conditional_edges(
            "execute_operation",
            self._should_save,
            {
                "save": "save_result",
                "skip": END,
                "error": "handle_error"
            }
        )

        workflow.add_edge("save_result", END)
        workflow.add_edge("handle_error", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "operation": "",
            "data": {},
            "storage_path": str(self.storage_path),
            "status": "pending",
            "steps_completed": [],
            "error": None,
            "result": None,
            "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": None
        }

    def _should_proceed(self, state: DocAssistantState) -> str:
        """判断是否继续执行"""
        if state.get("error"):
            return "error"
        return "proceed"

    def _should_execute(self, state: DocAssistantState) -> str:
        """判断是否执行操作"""
        if state.get("error"):
            return "error"
        return "execute"

    def _should_save(self, state: DocAssistantState) -> str:
        """判断是否保存结果"""
        if state.get("error"):
            return "error"

        operation = state.get("operation")
        # 只读操作不需要保存
        if operation in ["search_notes", "list_meetings", "summary"]:
            return "skip"
        return "save"

    @workflow_node("validate")
    async def _validate_node(self, state: DocAssistantState) -> DocAssistantState:
        """验证输入参数"""
        operation = state.get("operation", "")

        if not operation:
            state["error"] = "Operation not specified"
            return state

        valid_operations = [
            "generate_report", "organize_notes", "search_notes",
            "schedule_meeting", "list_meetings", "meeting_notes", "summary"
        ]

        if operation not in valid_operations:
            state["error"] = f"Invalid operation: {operation}"
            return state

        state["steps_completed"].append("validate")
        return state

    @workflow_node("load_data")
    async def _load_data_node(self, state: DocAssistantState) -> DocAssistantState:
        """加载现有数据"""
        operation = state["operation"]

        if operation in ["organize_notes", "search_notes"]:
            state["notes"] = self._load_json("notes.json", [])
        elif operation in ["schedule_meeting", "list_meetings", "meeting_notes"]:
            state["meetings"] = self._load_json("meetings.json", [])
        elif operation == "generate_report":
            state["notes"] = self._load_json("notes.json", [])
            state["meetings"] = self._load_json("meetings.json", [])

        state["steps_completed"].append("load_data")
        return state

    @workflow_node("execute_operation")
    async def _execute_operation_node(self, state: DocAssistantState) -> DocAssistantState:
        """执行指定操作"""
        operation = state["operation"]
        data = state.get("data", {})

        try:
            if operation == "generate_report":
                result = self._generate_report(state, data)
            elif operation == "organize_notes":
                result = self._organize_notes(state, data)
            elif operation == "search_notes":
                result = self._search_notes(state, data)
            elif operation == "schedule_meeting":
                result = self._schedule_meeting(state, data)
            elif operation == "list_meetings":
                result = self._list_meetings(state, data)
            elif operation == "meeting_notes":
                result = self._generate_meeting_notes(state, data)
            elif operation == "summary":
                result = self._generate_summary(state, data)
            else:
                result = {"success": False, "message": f"Unknown operation: {operation}"}

            state["result"] = result
            state["steps_completed"].append(f"execute_{operation}")
            state["status"] = "success"

            if not result.get("success"):
                state["error"] = result.get("message", "Operation failed")
                state["status"] = "error"

        except Exception as e:
            state["error"] = f"Execution error: {str(e)}"
            state["status"] = "error"

        return state

    @workflow_node("save_result")
    async def _save_result_node(self, state: DocAssistantState) -> DocAssistantState:
        """保存结果"""
        operation = state["operation"]
        result = state.get("result", {})

        try:
            if operation == "generate_report":
                # 保存报告到文件
                report_type = result.get("report_type", "report")
                output_path = self.storage_path / f"{report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(result["content"])
                result["output_path"] = str(output_path)

            elif operation == "organize_notes":
                self._save_json("notes.json", state["notes"])

            elif operation == "schedule_meeting":
                self._save_json("meetings.json", state["meetings"])

            elif operation == "meeting_notes":
                # 保存会议纪要
                meeting_id = result.get("meeting_id")
                output_path = self.storage_path / f"meeting_notes_{meeting_id}.md"
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(result["content"])
                result["output_path"] = str(output_path)

            state["steps_completed"].append("save_result")

        except Exception as e:
            state["error"] = f"Save error: {str(e)}"

        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return state

    @workflow_node("handle_error")
    async def _handle_error_node(self, state: DocAssistantState) -> DocAssistantState:
        """处理错误"""
        state["status"] = "error"
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return state

    def _generate_report(self, state: Dict, data: Dict) -> Dict:
        """生成报告"""
        report_type = data.get("report_type", ReportType.DAILY.value)
        title = data.get("title", f"{report_type.capitalize()} Report")

        content = f"# {title}\n\n"
        content += f"**Date:** {datetime.now().strftime('%Y-%m-%d')}\n\n"

        if report_type == ReportType.DAILY.value:
            content += self._generate_daily_report(data)
        elif report_type == ReportType.WEEKLY.value:
            content += self._generate_weekly_report(data)
        elif report_type == ReportType.MONTHLY.value:
            content += self._generate_monthly_report(data)
        elif report_type == ReportType.PROJECT.value:
            content += self._generate_project_report(data)
        elif report_type == ReportType.MEETING.value:
            content += self._generate_meeting_report(data)

        print(f"[Report] Generated {report_type} report")

        return {
            "success": True,
            "report_type": report_type,
            "content": content
        }

    def _generate_daily_report(self, data: Dict) -> str:
        """生成日报"""
        tasks = data.get("tasks", [])
        notes = data.get("notes", "")

        content = "## Today's Tasks\n\n"
        for i, task in enumerate(tasks, 1):
            status = task.get("status", "pending")
            content += f"{i}. [{status.upper()}] {task.get('title', '')}\n"

        content += "\n## Notes\n\n"
        content += notes or "No notes for today.\n"

        content += "\n## Tomorrow's Plan\n\n"
        content += "- [ ] Task 1\n- [ ] Task 2\n"

        return content

    def _generate_weekly_report(self, data: Dict) -> str:
        """生成周报"""
        achievements = data.get("achievements", [])
        metrics = data.get("metrics", {})

        content = "## Key Achievements\n\n"
        for achievement in achievements:
            content += f"- {achievement}\n"

        content += "\n## Metrics\n\n"
        for key, value in metrics.items():
            content += f"- **{key}:** {value}\n"

        content += "\n## Challenges & Solutions\n\n"
        content += "- Challenge 1: Description\n  - Solution: Details\n"

        content += "\n## Next Week's Goals\n\n"
        content += "1. Goal 1\n2. Goal 2\n3. Goal 3\n"

        return content

    def _generate_monthly_report(self, data: Dict) -> str:
        """生成月报"""
        summary = data.get("summary", "")
        highlights = data.get("highlights", [])

        content = "## Executive Summary\n\n"
        content += summary + "\n"

        content += "\n## Monthly Highlights\n\n"
        for highlight in highlights:
            content += f"- {highlight}\n"

        content += "\n## Statistics\n\n"
        content += "- Total tasks completed: X\n"
        content += "- Total hours worked: X\n"
        content += "- Projects completed: X\n"

        content += "\n## Next Month's Focus\n\n"
        content += "1. Focus area 1\n2. Focus area 2\n"

        return content

    def _generate_project_report(self, data: Dict) -> str:
        """生成项目报告"""
        project_name = data.get("project_name", "Project")
        milestones = data.get("milestones", [])
        risks = data.get("risks", [])

        content = f"## Project Overview\n\n{project_name}\n\n"

        content += "## Milestones\n\n"
        for milestone in milestones:
            status = milestone.get("status", "pending")
            content += f"- [{status.upper()}] {milestone.get('title', '')}\n"

        content += "\n## Risks & Issues\n\n"
        for risk in risks:
            content += f"- **{risk.get('title', '')}:** {risk.get('description', '')}\n"

        content += "\n## Next Steps\n\n"
        content += "1. Action item 1\n2. Action item 2\n"

        return content

    def _generate_meeting_report(self, data: Dict) -> str:
        """生成会议报告"""
        attendees = data.get("attendees", [])
        agenda = data.get("agenda", [])

        content = "## Attendees\n\n"
        for attendee in attendees:
            content += f"- {attendee}\n"

        content += "\n## Agenda\n\n"
        for item in agenda:
            content += f"- {item}\n"

        content += "\n## Discussion Points\n\n"
        content += "- Point 1\n- Point 2\n"

        content += "\n## Action Items\n\n"
        content += "- [ ] Action 1 - Assigned to: Person\n- [ ] Action 2 - Assigned to: Person\n"

        return content

    def _organize_notes(self, state: Dict, data: Dict) -> Dict:
        """整理笔记"""
        notes = data.get("content", "")
        tags = data.get("tags", [])

        # 创建笔记条目
        note = {
            "id": self._generate_id(),
            "content": notes,
            "tags": tags,
            "category": data.get("category", "general"),
            "created_at": datetime.now().isoformat()
        }

        state["notes"].append(note)
        print(f"[Notes] Organized note with {len(tags)} tags")

        return {"success": True, "note": note}

    def _search_notes(self, state: Dict, data: Dict) -> Dict:
        """搜索笔记"""
        query = data.get("query", "").lower()
        notes = state["notes"]

        results = []
        for note in notes:
            # 搜索内容
            if query in note["content"].lower():
                results.append(note)
                continue

            # 搜索标签
            if any(query in tag.lower() for tag in note.get("tags", [])):
                results.append(note)
                continue

            # 搜索分类
            if query in note.get("category", "").lower():
                results.append(note)

        print(f"[Notes] Found {len(results)} matching notes")

        return {"success": True, "results": results, "count": len(results)}

    def _schedule_meeting(self, state: Dict, data: Dict) -> Dict:
        """调度会议"""
        meeting = {
            "id": self._generate_id(),
            "title": data.get("title", ""),
            "description": data.get("description", ""),
            "date": data.get("date"),
            "time": data.get("time"),
            "duration": data.get("duration", 60),
            "attendees": data.get("attendees", []),
            "agenda": data.get("agenda", []),
            "location": data.get("location", ""),
            "created_at": datetime.now().isoformat()
        }

        state["meetings"].append(meeting)
        print(f"[Meeting] Scheduled: {meeting['title']} on {meeting['date']}")

        return {"success": True, "meeting": meeting}

    def _list_meetings(self, state: Dict, data: Dict) -> Dict:
        """列出会议"""
        meetings = state["meetings"]
        filters = data.get("filters", {})

        # 应用过滤
        if filters.get("date"):
            meetings = [m for m in meetings if m["date"] == filters["date"]]

        if filters.get("upcoming"):
            today = datetime.now().strftime("%Y-%m-%d")
            meetings = [m for m in meetings if m["date"] >= today]

        print(f"[Meeting] Found {len(meetings)} meetings")

        return {"success": True, "meetings": meetings, "count": len(meetings)}

    def _generate_meeting_notes(self, state: Dict, data: Dict) -> Dict:
        """生成会议纪要"""
        meeting_id = data.get("meeting_id")

        # 查找会议
        meeting = None
        for m in state["meetings"]:
            if m["id"] == meeting_id:
                meeting = m
                break

        if not meeting:
            return {"success": False, "message": "Meeting not found"}

        # 生成会议纪要
        content = f"# Meeting Notes: {meeting['title']}\n\n"
        content += f"**Date:** {meeting['date']}\n"
        content += f"**Time:** {meeting['time']}\n"
        content += f"**Location:** {meeting['location']}\n\n"

        content += "## Attendees\n\n"
        for attendee in meeting["attendees"]:
            content += f"- {attendee}\n"

        content += "\n## Agenda\n\n"
        for i, item in enumerate(meeting["agenda"], 1):
            content += f"{i}. {item}\n"

        content += "\n## Discussion Points\n\n"
        content += data.get("discussions", "- [Discussion points will be added during meeting]\n")

        content += "\n## Decisions Made\n\n"
        content += data.get("decisions", "- [Decisions will be recorded]\n")

        content += "\n## Action Items\n\n"
        action_items = data.get("action_items", [])
        if action_items:
            for item in action_items:
                content += f"- [ ] {item.get('task', '')} - {item.get('assignee', 'Unassigned')}\n"
        else:
            content += "- [Action items will be tracked]\n"

        content += "\n## Next Meeting\n\n"
        content += f"- Date: [To be scheduled]\n"

        print(f"[Meeting] Generated notes for {meeting['title']}")

        return {
            "success": True,
            "meeting_id": meeting_id,
            "content": content
        }

    def _generate_summary(self, state: Dict, data: Dict) -> Dict:
        """生成摘要"""
        text = data.get("text", "")
        max_length = data.get("max_length", 200)

        # 简单摘要：取前N个字符
        if len(text) <= max_length:
            summary = text
        else:
            summary = text[:max_length] + "..."

        # 提取关键点
        sentences = re.split(r'[.!?]+', text)
        key_points = [s.strip() for s in sentences if len(s.strip()) > 20][:3]

        print(f"[Summary] Generated summary ({len(summary)} chars)")

        return {
            "success": True,
            "summary": summary,
            "key_points": key_points
        }

    def _generate_id(self) -> str:
        """生成唯一ID"""
        return datetime.now().strftime("%Y%m%d%H%M%S")

    def _load_json(self, filename: str, default: Any) -> Any:
        """加载JSON文件"""
        file_path = self.storage_path / filename
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return default

    def _save_json(self, filename: str, data: Any) -> None:
        """保存JSON文件"""
        file_path = self.storage_path / filename
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    async def execute_operation(
        self,
        operation: str,
        data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        执行文档助手操作

        Args:
            operation: 操作类型
                - generate_report: 生成报告
                - organize_notes: 整理笔记
                - search_notes: 搜索笔记
                - schedule_meeting: 调度会议
                - list_meetings: 列出会议
                - meeting_notes: 生成会议纪要
                - summary: 生成摘要
            data: 操作数据

        Returns:
            执行结果
        """
        input_data = {
            "operation": operation,
            "data": data or {}
        }

        print("=" * 50)
        print(f"{self.name} - {operation}")
        print("=" * 50)
        print("-" * 50)

        result = await self.execute(input_data)

        print("\n" + "=" * 50)
        print(f"Status: {result['status']}")
        if result.get('result', {}).get('output_path'):
            print(f"Output: {result['result']['output_path']}")
        if result.get('error'):
            print(f"Error: {result['error']}")
        print("=" * 50)

        return result
