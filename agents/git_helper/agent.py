"""
Git助手智能体 - 合并Git操作功能

功能：
- 智能提交（commit）
- 分支管理（branch）
- 冲突解决（conflict）
- 变更日志（changelog）
"""
import subprocess
import re
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType
from agents.shared.types import (
    VersionControlState,
    GitCommitResult,
    GitBranchResult,
    GitConflictResult,
    ChangelogEntry
)


class GitHelperAgent(BaseAgent):
    """
    Git助手智能体

    支持的操作（通过operation参数指定）：
    - commit: 智能提交代码
    - branch: 管理分支
    - conflict: 解决冲突
    - changelog: 生成变更日志
    """

    def __init__(
        self,
        agent_id: str = "git_helper",
        name: str = "Git助手",
        description: str = "Git版本控制助手，支持提交、分支、冲突解决和变更日志"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建Git助手工作流"""
        workflow = StateGraph(VersionControlState)

        workflow.add_node("validate_repo", self._validate_repo_node)
        workflow.add_node("execute_operation", self._execute_operation_node)
        workflow.add_node("generate_report", self._generate_report_node)

        workflow.set_entry_point("validate_repo")
        workflow.add_edge("validate_repo", "execute_operation")
        workflow.add_edge("execute_operation", "generate_report")
        workflow.add_edge("generate_report", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "operation": "",
            "target_path": "",
            "options": {},
            "results": [],
            "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": None,
            "status": "idle",
            "error": None
        }

    async def _validate_repo_node(self, state: VersionControlState) -> VersionControlState:
        """验证Git仓库"""
        target_path = Path(state.get("target_path", "."))

        if not target_path.exists():
            state["error"] = f"Path not found: {target_path}"
            state["status"] = "error"
            return state

        # 检查是否是Git仓库
        git_dir = target_path / ".git"
        if not git_dir.exists():
            state["error"] = f"Not a Git repository: {target_path}"
            state["status"] = "error"
            return state

        state["status"] = "validated"
        print(f"Validated Git repository: {target_path}")
        return state

    async def _execute_operation_node(self, state: VersionControlState) -> VersionControlState:
        """执行指定的Git操作"""
        operation = state.get("operation", "")
        options = state.get("options", {})
        target_path = state.get("target_path", ".")

        try:
            if operation == "commit":
                result = await self._smart_commit(target_path, options)
            elif operation == "branch":
                result = await self._manage_branches(target_path, options)
            elif operation == "conflict":
                result = await self._resolve_conflicts(target_path, options)
            elif operation == "changelog":
                result = await self._generate_changelog(target_path, options)
            else:
                state["error"] = f"Unknown operation: {operation}"
                state["status"] = "error"
                return state

            state["results"] = [result]
            state["status"] = "completed"

        except Exception as e:
            state["error"] = f"Operation failed: {e}"
            state["status"] = "error"

        return state

    async def _smart_commit(self, repo_path: str, options: Dict) -> Dict[str, Any]:
        """智能提交代码"""
        message = options.get("message", "Update code")
        add_all = options.get("add_all", True)
        amend = options.get("amend", False)

        print(f"Creating commit: {message}")

        # 添加文件到暂存区
        if add_all:
            await self._run_git_command(repo_path, ["git", "add", "-A"])

        # 创建提交
        commit_args = ["git", "commit", "-m", message]
        if amend:
            commit_args.append("--amend")

        result = await self._run_git_command(repo_path, commit_args)

        # 获取提交信息
        log_result = await self._run_git_command(
            repo_path,
            ["git", "log", "-1", '--format="%H|%h|%an|%ad|%s"', "--date=iso"]
        )

        parts = log_result.strip('"').split("|")
        commit_info: GitCommitResult = {
            "hash": parts[0],
            "short_hash": parts[1],
            "author": parts[2],
            "date": parts[3],
            "message": parts[4],
            "files_changed": [],
            "branch": await self._get_current_branch(repo_path)
        }

        return {"operation": "commit", "data": commit_info}

    async def _manage_branches(self, repo_path: str, options: Dict) -> Dict[str, Any]:
        """管理分支"""
        action = options.get("action", "list")
        branch_name = options.get("branch_name")

        if action == "list":
            # 列出所有分支
            result = await self._run_git_command(repo_path, ["git", "branch", "-a"])
            branches = []
            current = await self._get_current_branch(repo_path)

            for line in result.split("\n"):
                if line.strip():
                    is_current = line.startswith("*")
                    name = line.replace("*", "").strip()
                    is_remote = name.startswith("remotes/")

                    branch_info: GitBranchResult = {
                        "name": name.replace("remotes/", ""),
                        "is_current": is_current or name == current,
                        "is_remote": is_remote,
                        "commit_hash": "",
                        "tracking": None
                    }
                    branches.append(branch_info)

            return {"operation": "branch", "action": "list", "data": branches}

        elif action == "create":
            if not branch_name:
                raise ValueError("branch_name is required for create action")

            await self._run_git_command(repo_path, ["git", "branch", branch_name])
            return {"operation": "branch", "action": "create", "branch": branch_name}

        elif action == "checkout":
            if not branch_name:
                raise ValueError("branch_name is required for checkout action")

            await self._run_git_command(repo_path, ["git", "checkout", branch_name])
            return {"operation": "branch", "action": "checkout", "branch": branch_name}

        elif action == "delete":
            if not branch_name:
                raise ValueError("branch_name is required for delete action")

            force = options.get("force", False)
            args = ["git", "branch", "-d" if not force else "-D", branch_name]
            await self._run_git_command(repo_path, args)
            return {"operation": "branch", "action": "delete", "branch": branch_name}

        else:
            raise ValueError(f"Unknown branch action: {action}")

    async def _resolve_conflicts(self, repo_path: str, options: Dict) -> Dict[str, Any]:
        """解决合并冲突"""
        strategy = options.get("strategy", "manual")
        file_path = options.get("file_path")

        print(f"Resolving conflicts with strategy: {strategy}")

        # 检查冲突状态
        status_result = await self._run_git_command(repo_path, ["git", "status"])
        has_conflicts = "both modified" in status_result.lower() or "Unmerged paths" in status_result

        if not has_conflicts:
            return {"operation": "conflict", "status": "no_conflicts"}

        conflict_result: GitConflictResult = {
            "file_path": file_path or "multiple",
            "conflicts_resolved": 0,
            "conflicts_remaining": 0,
            "resolution_method": strategy,
            "status": "resolved"
        }

        if strategy == "theirs":
            # 使用对方版本
            if file_path:
                await self._run_git_command(repo_path, ["git", "checkout", "--theirs", file_path])
                await self._run_git_command(repo_path, ["git", "add", file_path])
                conflict_result["conflicts_resolved"] = 1
        elif strategy == "ours":
            # 使用我方版本
            if file_path:
                await self._run_git_command(repo_path, ["git", "checkout", "--ours", file_path])
                await self._run_git_command(repo_path, ["git", "add", file_path])
                conflict_result["conflicts_resolved"] = 1
        elif strategy == "abort":
            # 中止合并
            await self._run_git_command(repo_path, ["git", "merge", "--abort"])
            conflict_result["status"] = "aborted"
        else:
            # 手动解决，提供指导
            conflict_result["status"] = "manual"

        return {"operation": "conflict", "data": conflict_result}

    async def _generate_changelog(self, repo_path: str, options: Dict) -> Dict[str, Any]:
        """生成变更日志"""
        max_count = options.get("max_count", 50)
        tag_from = options.get("from_tag")
        tag_to = options.get("to_tag", "HEAD")

        # 获取提交日志
        range_spec = f"{tag_from}..{tag_to}" if tag_from else f"-{max_count}"
        log_result = await self._run_git_command(
            repo_path,
            ["git", "log", range_spec, '--pretty=format:"%H|%ad|%s"', "--date=short"]
        )

        entries: List[ChangelogEntry] = []
        current_version = tag_to or "unreleased"

        for line in log_result.split("\n"):
            if not line.strip():
                continue

            parts = line.strip('"').split("|")
            if len(parts) >= 3:
                entries.append({
                    "version": current_version,
                    "date": parts[1],
                    "changes": [parts[2]],
                    "type": self._classify_commit_message(parts[2])
                })

        return {
            "operation": "changelog",
            "data": {
                "entries": entries,
                "total_changes": len(entries),
                "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        }

    def _classify_commit_message(self, message: str) -> str:
        """分类提交消息类型"""
        msg_lower = message.lower()

        if any(prefix in msg_lower for prefix in ["feat", "add", "new"]):
            return "added"
        elif any(prefix in msg_lower for prefix in ["fix", "bug", "patch"]):
            return "fixed"
        elif any(prefix in msg_lower for prefix in ["refactor", "improve"]):
            return "changed"
        elif any(prefix in msg_lower for prefix in ["remove", "delete"]):
            return "removed"
        elif any(prefix in msg_lower for prefix in ["security", "vulnerability"]):
            return "security"
        else:
            return "changed"

    async def _get_current_branch(self, repo_path: str) -> str:
        """获取当前分支名"""
        try:
            result = await self._run_git_command(repo_path, ["git", "branch", "--show-current"])
            return result.strip()
        except:
            return "HEAD"

    async def _run_git_command(self, repo_path: str, args: List[str]) -> str:
        """执行Git命令"""
        result = subprocess.run(
            args,
            cwd=repo_path,
            capture_output=True,
            text=True,
            check=False
        )

        if result.returncode != 0 and "fatal" in result.stderr.lower():
            raise RuntimeError(f"Git command failed: {result.stderr}")

        return result.stdout

    async def _generate_report_node(self, state: VersionControlState) -> VersionControlState:
        """生成操作报告"""
        results = state.get("results", [])

        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if results:
            print(f"\nGit operation completed!")
            print(f"Operation: {state.get('operation')}")
            print(f"Results: {len(results)}")
            print(f"Status: {state.get('status')}")

        return state

    async def execute(
        self,
        operation: str,
        target_path: str = ".",
        options: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        执行Git操作

        Args:
            operation: 操作类型 (commit/branch/conflict/changelog)
            target_path: 仓库路径
            options: 操作选项

        Returns:
            操作结果
        """
        input_data = {
            "operation": operation,
            "target_path": target_path,
            "options": options or {}
        }

        print("=" * 50)
        print(f"{self.name}")
        print("=" * 50)
        print(f"Operation: {operation}")
        print(f"Path: {target_path}")
        print("-" * 50)

        result = await super().execute(input_data)

        return result
