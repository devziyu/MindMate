"""
发布管理器智能体

功能：
- 版本管理
- 标签创建
- 发布流程
- 回滚管理
"""
import subprocess
from typing import Dict, Any, List
from datetime import datetime
from pathlib import Path
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType
from agents.shared.types import VersionControlState, ReleaseInfo


class ReleaseManagerAgent(BaseAgent):
    """
    发布管理器智能体

    支持的操作（通过operation参数指定）：
    - version: 管理版本号
    - tag: 创建/删除标签
    - release: 执行发布流程
    - rollback: 回滚到指定版本
    """

    def __init__(
        self,
        agent_id: str = "release_manager",
        name: str = "发布管理器",
        description: str = "管理版本发布，包括版本号、标签和回滚"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建发布管理工作流"""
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

        git_dir = target_path / ".git"
        if not git_dir.exists():
            state["error"] = f"Not a Git repository: {target_path}"
            state["status"] = "error"
            return state

        state["status"] = "validated"
        print(f"Validated repository: {target_path}")
        return state

    async def _execute_operation_node(self, state: VersionControlState) -> VersionControlState:
        """执行指定的发布操作"""
        operation = state.get("operation", "")
        options = state.get("options", {})
        target_path = state.get("target_path", ".")

        try:
            if operation == "version":
                result = await self._manage_version(target_path, options)
            elif operation == "tag":
                result = await self._manage_tags(target_path, options)
            elif operation == "release":
                result = await self._create_release(target_path, options)
            elif operation == "rollback":
                result = await self._rollback_release(target_path, options)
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

    async def _manage_version(self, repo_path: str, options: Dict) -> Dict[str, Any]:
        """管理版本号"""
        action = options.get("action", "bump")
        version_type = options.get("type", "patch")  # major, minor, patch
        custom_version = options.get("version")

        if action == "get":
            # 获取当前版本
            current_version = await self._get_current_version(repo_path)
            return {
                "operation": "version",
                "action": "get",
                "current_version": current_version
            }

        elif action == "bump":
            # 自动升级版本号
            current_version = await self._get_current_version(repo_path)
            new_version = self._increment_version(current_version, version_type)

            # 更新版本文件
            await self._update_version_file(repo_path, new_version)

            return {
                "operation": "version",
                "action": "bump",
                "old_version": current_version,
                "new_version": new_version
            }

        elif action == "set":
            # 设置自定义版本
            if not custom_version:
                raise ValueError("version is required for set action")

            await self._update_version_file(repo_path, custom_version)

            return {
                "operation": "version",
                "action": "set",
                "new_version": custom_version
            }

        else:
            raise ValueError(f"Unknown version action: {action}")

    async def _manage_tags(self, repo_path: str, options: Dict) -> Dict[str, Any]:
        """管理Git标签"""
        action = options.get("action", "list")
        tag_name = options.get("tag_name")
        message = options.get("message", "")
        commit_hash = options.get("commit", "HEAD")

        if action == "list":
            # 列出所有标签
            result = await self._run_git_command(repo_path, ["git", "tag", "-l", "-n9"])
            tags = []

            for line in result.split("\n"):
                if line.strip():
                    parts = line.split(None, 1)
                    tag_name_only = parts[0]
                    tag_msg = parts[1] if len(parts) > 1 else ""
                    tags.append({
                        "name": tag_name_only,
                        "message": tag_msg.strip()
                    })

            return {
                "operation": "tag",
                "action": "list",
                "tags": tags,
                "total": len(tags)
            }

        elif action == "create":
            if not tag_name:
                raise ValueError("tag_name is required for create action")

            # 创建标签
            args = ["git", "tag", "-a", tag_name]
            if message:
                args.extend(["-m", message])
            args.append(commit_hash)

            await self._run_git_command(repo_path, args)

            # 获取标签信息
            tag_info = await self._get_tag_info(repo_path, tag_name)

            return {
                "operation": "tag",
                "action": "create",
                "tag": tag_info
            }

        elif action == "delete":
            if not tag_name:
                raise ValueError("tag_name is required for delete action")

            # 删除本地标签
            await self._run_git_command(repo_path, ["git", "tag", "-d", tag_name])

            # 删除远程标签
            await self._run_git_command(repo_path, ["git", "push", "origin", f":refs/tags/{tag_name}"])

            return {
                "operation": "tag",
                "action": "delete",
                "tag": tag_name,
                "deleted": True
            }

        elif action == "push":
            # 推送标签到远程
            tag_pattern = options.get("tag", "--tags")
            await self._run_git_command(repo_path, ["git", "push", "origin", tag_pattern])

            return {
                "operation": "tag",
                "action": "push",
                "tag": tag_pattern,
                "pushed": True
            }

        else:
            raise ValueError(f"Unknown tag action: {action}")

    async def _create_release(self, repo_path: str, options: Dict) -> Dict[str, Any]:
        """创建发布"""
        version = options.get("version")
        branch = options.get("branch", "main")
        notes = options.get("notes", "")
        pre_release = options.get("pre_release", False)

        if not version:
            # 尝试从package.json或VERSION文件获取
            version = await self._get_current_version(repo_path)

        print(f"Creating release for version: {version}")

        # 1. 创建标签
        tag_name = f"v{version}"
        tag_message = f"Release {version}"

        await self._run_git_command(
            repo_path,
            ["git", "tag", "-a", tag_name, "-m", tag_message]
        )

        # 2. 获取提交信息
        commit_result = await self._run_git_command(
            repo_path,
            ["git", "rev-parse", tag_name]
        )
        commit_hash = commit_result.strip()

        # 3. 构建发布信息
        release_info: ReleaseInfo = {
            "version": version,
            "tag_name": tag_name,
            "branch": branch,
            "commit_hash": commit_hash,
            "release_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "notes": notes,
            "assets": []
        }

        # 4. 推送标签（可选）
        if options.get("push_tag", True):
            await self._run_git_command(repo_path, ["git", "push", "origin", tag_name])
            release_info["pushed"] = True

        return {
            "operation": "release",
            "action": "create",
            "release": release_info
        }

    async def _rollback_release(self, repo_path: str, options: Dict) -> Dict[str, Any]:
        """回滚到指定版本"""
        target_version = options.get("version")
        target_tag = options.get("tag")
        create_rollback_branch = options.get("create_branch", True)

        if not target_version and not target_tag:
            raise ValueError("Either version or tag is required for rollback")

        target_ref = target_tag or f"v{target_version}"

        print(f"Rolling back to: {target_ref}")

        # 获取当前分支
        current_branch = await self._get_current_branch(repo_path)

        # 获取当前HEAD
        current_head = await self._run_git_command(repo_path, ["git", "rev-parse", "HEAD"])
        current_head = current_head.strip()

        # 创建回滚分支
        if create_rollback_branch:
            backup_branch = f"rollback-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            await self._run_git_command(repo_path, ["git", "branch", backup_branch, current_head])

        # 检出到目标版本
        await self._run_git_command(repo_path, ["git", "checkout", target_ref])

        return {
            "operation": "rollback",
            "target": target_ref,
            "previous_head": current_head,
            "backup_branch": backup_branch if create_rollback_branch else None,
            "rollback_complete": True
        }

    async def _get_current_version(self, repo_path: str) -> str:
        """获取当前版本号"""
        # 尝试从多个来源获取版本号
        repo_path_obj = Path(repo_path)

        # 1. 检查VERSION文件
        version_file = repo_path_obj / "VERSION"
        if version_file.exists():
            with open(version_file, 'r') as f:
                return f.read().strip()

        # 2. 检查package.json
        package_json = repo_path_obj / "package.json"
        if package_json.exists():
            import json
            with open(package_json, 'r') as f:
                data = json.load(f)
                return data.get("version", "0.0.0")

        # 3. 检查pyproject.toml
        pyproject_toml = repo_path_obj / "pyproject.toml"
        if pyproject_toml.exists():
            import re
            with open(pyproject_toml, 'r') as f:
                content = f.read()
                match = re.search(r'version\s*=\s*["\']([^"\']+)["\']', content)
                if match:
                    return match.group(1)

        # 4. 从Git标签获取最新版本
        try:
            result = await self._run_git_command(repo_path, ["git", "describe", "--tags", "--abbrev=0"])
            version = result.strip().lstrip('v')
            if version:
                return version
        except:
            pass

        return "0.0.0"

    async def _update_version_file(self, repo_path: str, new_version: str) -> None:
        """更新版本文件"""
        repo_path_obj = Path(repo_path)

        # 更新VERSION文件
        version_file = repo_path_obj / "VERSION"
        with open(version_file, 'w') as f:
            f.write(new_version)

        # 更新package.json（如果存在）
        package_json = repo_path_obj / "package.json"
        if package_json.exists():
            import json
            with open(package_json, 'r') as f:
                data = json.load(f)
            data["version"] = new_version
            with open(package_json, 'w') as f:
                json.dump(data, f, indent=2)

        # 更新pyproject.toml（如果存在）
        pyproject_toml = repo_path_obj / "pyproject.toml"
        if pyproject_toml.exists():
            import re
            with open(pyproject_toml, 'r') as f:
                content = f.read()

            # 替换版本号
            content = re.sub(
                r'version\s*=\s*["\'][^"\']+["\']',
                f'version = "{new_version}"',
                content
            )

            with open(pyproject_toml, 'w') as f:
                f.write(content)

    def _increment_version(self, version: str, increment_type: str) -> str:
        """升级版本号"""
        parts = version.split(".")

        if len(parts) < 3:
            parts.extend(["0"] * (3 - len(parts)))

        major, minor, patch = int(parts[0]), int(parts[1]), int(parts[2])

        if increment_type == "major":
            major += 1
            minor = 0
            patch = 0
        elif increment_type == "minor":
            minor += 1
            patch = 0
        elif increment_type == "patch":
            patch += 1

        # 处理预发布标识
        pre_release = ""
        if "-" in version:
            pre_release = version.split("-")[1]

        new_version = f"{major}.{minor}.{patch}"
        if pre_release:
            new_version += f"-{pre_release}"

        return new_version

    async def _get_tag_info(self, repo_path: str, tag_name: str) -> Dict[str, Any]:
        """获取标签详细信息"""
        try:
            result = await self._run_git_command(
                repo_path,
                ["git", "show", tag_name, "--quiet", '--format="%H|%ad|%s"', "--date=iso"]
            )
            parts = result.strip('"').split("|")
            return {
                "name": tag_name,
                "commit": parts[0],
                "date": parts[1],
                "message": parts[2] if len(parts) > 2 else ""
            }
        except:
            return {"name": tag_name}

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
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        results = state.get("results", [])
        if results:
            print(f"\nRelease operation completed!")
            print(f"Operation: {state.get('operation')}")
            print(f"Status: {state.get('status')}")

        return state

    async def execute(
        self,
        operation: str,
        target_path: str = ".",
        options: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        执行发布管理操作

        Args:
            operation: 操作类型 (version/tag/release/rollback)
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
