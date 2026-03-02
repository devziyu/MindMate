"""
项目追踪器智能体实现

提供任务管理、时间追踪和目标追踪功能。
"""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from pathlib import Path
from enum import Enum
import json

from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType, workflow_node


class TaskStatus(Enum):
    """任务状态"""
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    BLOCKED = "blocked"


class TaskPriority(Enum):
    """任务优先级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class ProjectTrackerState(Dict[str, Any]):
    """项目追踪器状态类型"""
    operation: str
    data: Dict[str, Any]
    storage_path: str
    status: str
    steps_completed: List[str]
    error: Optional[str]
    result: Optional[Dict[str, Any]]
    start_time: str
    end_time: Optional[str]


class ProjectTrackerAgent(BaseAgent):
    """
    项目追踪器智能体

    功能：
    - operation=add_task: 添加任务
    - operation=list_tasks: 列出任务
    - operation=update_task: 更新任务状态
    - operation=track_time: 记录时间
    - operation=get_summary: 获取时间统计
    - operation=add_goal: 添加目标
    - operation=track_goal: 追踪目标进度
    - operation=report: 生成项目报告
    """

    def __init__(
        self,
        agent_id: str = "project_tracker",
        name: str = "项目追踪器",
        description: str = "任务管理、时间追踪和目标追踪"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )
        self.storage_path = Path("data/project_tracker")
        self.storage_path.mkdir(parents=True, exist_ok=True)

    def build_graph(self) -> StateGraph:
        """构建项目追踪工作流"""
        workflow = StateGraph(ProjectTrackerState)

        workflow.add_node("validate", self._validate_node)
        workflow.add_node("load_data", self._load_data_node)
        workflow.add_node("execute_operation", self._execute_operation_node)
        workflow.add_node("save_data", self._save_data_node)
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
                "save": "save_data",
                "skip": END,
                "error": "handle_error"
            }
        )

        workflow.add_edge("save_data", END)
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

    def _should_proceed(self, state: ProjectTrackerState) -> str:
        """判断是否继续执行"""
        if state.get("error"):
            return "error"
        return "proceed"

    def _should_execute(self, state: ProjectTrackerState) -> str:
        """判断是否执行操作"""
        if state.get("error"):
            return "error"
        return "execute"

    def _should_save(self, state: ProjectTrackerState) -> str:
        """判断是否保存数据"""
        if state.get("error"):
            return "error"

        operation = state.get("operation")
        # 只读操作不需要保存
        if operation in ["list_tasks", "get_summary", "track_goal", "report"]:
            return "skip"
        return "save"

    @workflow_node("validate")
    async def _validate_node(self, state: ProjectTrackerState) -> ProjectTrackerState:
        """验证输入参数"""
        operation = state.get("operation", "")

        if not operation:
            state["error"] = "Operation not specified"
            return state

        valid_operations = [
            "add_task", "list_tasks", "update_task", "track_time",
            "get_summary", "add_goal", "track_goal", "report"
        ]

        if operation not in valid_operations:
            state["error"] = f"Invalid operation: {operation}"
            return state

        state["steps_completed"].append("validate")
        return state

    @workflow_node("load_data")
    async def _load_data_node(self, state: ProjectTrackerState) -> ProjectTrackerState:
        """加载现有数据"""
        operation = state["operation"]

        # 根据操作类型加载相应的数据文件
        if operation in ["add_task", "list_tasks", "update_task"]:
            state["tasks"] = self._load_json("tasks.json", [])
        elif operation in ["track_time", "get_summary"]:
            state["time_logs"] = self._load_json("time_logs.json", [])
        elif operation in ["add_goal", "track_goal"]:
            state["goals"] = self._load_json("goals.json", [])
        elif operation == "report":
            state["tasks"] = self._load_json("tasks.json", [])
            state["time_logs"] = self._load_json("time_logs.json", [])
            state["goals"] = self._load_json("goals.json", [])

        state["steps_completed"].append("load_data")
        return state

    @workflow_node("execute_operation")
    async def _execute_operation_node(self, state: ProjectTrackerState) -> ProjectTrackerState:
        """执行指定操作"""
        operation = state["operation"]
        data = state.get("data", {})

        try:
            if operation == "add_task":
                result = self._add_task(state, data)
            elif operation == "list_tasks":
                result = self._list_tasks(state, data)
            elif operation == "update_task":
                result = self._update_task(state, data)
            elif operation == "track_time":
                result = self._track_time(state, data)
            elif operation == "get_summary":
                result = self._get_summary(state, data)
            elif operation == "add_goal":
                result = self._add_goal(state, data)
            elif operation == "track_goal":
                result = self._track_goal(state, data)
            elif operation == "report":
                result = self._generate_report(state, data)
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

    @workflow_node("save_data")
    async def _save_data_node(self, state: ProjectTrackerState) -> ProjectTrackerState:
        """保存数据"""
        operation = state["operation"]

        try:
            if operation in ["add_task", "update_task"]:
                self._save_json("tasks.json", state["tasks"])
            elif operation == "track_time":
                self._save_json("time_logs.json", state["time_logs"])
            elif operation == "add_goal":
                self._save_json("goals.json", state["goals"])

            state["steps_completed"].append("save_data")

        except Exception as e:
            state["error"] = f"Save error: {str(e)}"

        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return state

    @workflow_node("handle_error")
    async def _handle_error_node(self, state: ProjectTrackerState) -> ProjectTrackerState:
        """处理错误"""
        state["status"] = "error"
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return state

    def _add_task(self, state: Dict, data: Dict) -> Dict:
        """添加任务"""
        task = {
            "id": self._generate_id(),
            "title": data.get("title", ""),
            "description": data.get("description", ""),
            "status": data.get("status", TaskStatus.TODO.value),
            "priority": data.get("priority", TaskPriority.MEDIUM.value),
            "assignee": data.get("assignee", ""),
            "tags": data.get("tags", []),
            "created_at": datetime.now().isoformat(),
            "due_date": data.get("due_date")
        }

        state["tasks"].append(task)
        print(f"[Task] Added: {task['title']}")

        return {"success": True, "task": task}

    def _list_tasks(self, state: Dict, data: Dict) -> Dict:
        """列出任务"""
        tasks = state["tasks"]
        filters = data.get("filters", {})

        # 应用过滤
        if filters.get("status"):
            tasks = [t for t in tasks if t["status"] == filters["status"]]
        if filters.get("priority"):
            tasks = [t for t in tasks if t["priority"] == filters["priority"]]
        if filters.get("assignee"):
            tasks = [t for t in tasks if t["assignee"] == filters["assignee"]]

        print(f"[Task] Found {len(tasks)} tasks")

        return {"success": True, "tasks": tasks, "count": len(tasks)}

    def _update_task(self, state: Dict, data: Dict) -> Dict:
        """更新任务状态"""
        task_id = data.get("task_id")
        updates = data.get("updates", {})

        for task in state["tasks"]:
            if task["id"] == task_id:
                task.update(updates)
                task["updated_at"] = datetime.now().isoformat()
                print(f"[Task] Updated: {task['title']}")
                return {"success": True, "task": task}

        return {"success": False, "message": "Task not found"}

    def _track_time(self, state: Dict, data: Dict) -> Dict:
        """记录时间"""
        time_log = {
            "id": self._generate_id(),
            "task_id": data.get("task_id"),
            "description": data.get("description", ""),
            "duration_minutes": data.get("duration_minutes", 0),
            "date": data.get("date", datetime.now().strftime("%Y-%m-%d")),
            "tags": data.get("tags", []),
            "created_at": datetime.now().isoformat()
        }

        state["time_logs"].append(time_log)
        print(f"[Time] Logged {time_log['duration_minutes']}min for {time_log['description']}")

        return {"success": True, "time_log": time_log}

    def _get_summary(self, state: Dict, data: Dict) -> Dict:
        """获取时间统计"""
        time_logs = state["time_logs"]
        date_range = data.get("date_range", {})

        # 过滤日期范围
        if date_range.get("start"):
            time_logs = [
                t for t in time_logs
                if t["date"] >= date_range["start"]
            ]
        if date_range.get("end"):
            time_logs = [
                t for t in time_logs
                if t["date"] <= date_range["end"]
            ]

        total_minutes = sum(t["duration_minutes"] for t in time_logs)
        total_hours = total_minutes / 60

        # 按任务分组
        by_task = {}
        for log in time_logs:
            task_id = log.get("task_id", "uncategorized")
            if task_id not in by_task:
                by_task[task_id] = 0
            by_task[task_id] += log["duration_minutes"]

        print(f"[Time] Total: {total_hours:.1f}h across {len(time_logs)} entries")

        return {
            "success": True,
            "total_minutes": total_minutes,
            "total_hours": round(total_hours, 2),
            "entry_count": len(time_logs),
            "by_task": by_task
        }

    def _add_goal(self, state: Dict, data: Dict) -> Dict:
        """添加目标"""
        goal = {
            "id": self._generate_id(),
            "title": data.get("title", ""),
            "description": data.get("description", ""),
            "target_value": data.get("target_value", 100),
            "current_value": data.get("current_value", 0),
            "unit": data.get("unit", ""),
            "deadline": data.get("deadline"),
            "created_at": datetime.now().isoformat()
        }

        state["goals"].append(goal)
        print(f"[Goal] Added: {goal['title']}")

        return {"success": True, "goal": goal}

    def _track_goal(self, state: Dict, data: Dict) -> Dict:
        """追踪目标进度"""
        goals = state["goals"]
        goal_id = data.get("goal_id")

        for goal in goals:
            if goal["id"] == goal_id:
                progress = (goal["current_value"] / goal["target_value"]) * 100
                remaining = goal["target_value"] - goal["current_value"]

                print(f"[Goal] {goal['title']}: {progress:.1f}% complete")

                return {
                    "success": True,
                    "goal": goal,
                    "progress": round(progress, 2),
                    "remaining": remaining
                }

        return {"success": False, "message": "Goal not found"}

    def _generate_report(self, state: Dict, data: Dict) -> Dict:
        """生成项目报告"""
        tasks = state["tasks"]
        time_logs = state["time_logs"]
        goals = state["goals"]

        # 任务统计
        task_stats = {
            "total": len(tasks),
            "by_status": {},
            "by_priority": {}
        }

        for task in tasks:
            status = task["status"]
            priority = task["priority"]

            task_stats["by_status"][status] = task_stats["by_status"].get(status, 0) + 1
            task_stats["by_priority"][priority] = task_stats["by_priority"].get(priority, 0) + 1

        # 时间统计
        total_minutes = sum(t["duration_minutes"] for t in time_logs)

        # 目标统计
        goal_progress = []
        for goal in goals:
            progress = (goal["current_value"] / goal["target_value"]) * 100
            goal_progress.append({
                "title": goal["title"],
                "progress": round(progress, 2)
            })

        report = {
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "tasks": task_stats,
            "time": {
                "total_hours": round(total_minutes / 60, 2),
                "total_entries": len(time_logs)
            },
            "goals": goal_progress
        }

        print(f"[Report] Generated project report")

        return {"success": True, "report": report}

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
        执行项目管理操作

        Args:
            operation: 操作类型
                - add_task: 添加任务
                - list_tasks: 列出任务
                - update_task: 更新任务
                - track_time: 记录时间
                - get_summary: 获取时间统计
                - add_goal: 添加目标
                - track_goal: 追踪目标
                - report: 生成报告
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
        if result.get('result'):
            print(f"Result: {result['result']}")
        if result.get('error'):
            print(f"Error: {result['error']}")
        print("=" * 50)

        return result
