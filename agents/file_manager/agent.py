"""
文件管理器智能体

合并了以下智能体的功能：
- file_organizer: 文件整理
- duplicate_finder: 重复文件查找
- backup_manager: 备份管理
- file_cleaner: 文件清理
- archive_manager: 归档管理

支持的操作：
- organize: 按类型/日期整理文件
- find_duplicates: 查找重复文件
- backup: 创建备份
- clean: 清理临时文件
- archive: 归档旧文件
"""
from typing import Dict, Any, List
from datetime import datetime, timedelta
from pathlib import Path
from langgraph.graph import StateGraph, END
import asyncio
import shutil
import json
import zipfile
import re

from agents.core import BaseAgent, AgentType
from services.file_ops.service import file_ops


class FileManagerAgent(BaseAgent):
    """
    文件管理器智能体

    统一的文件管理操作接口，支持多种文件管理任务。
    """

    # 文件类型映射
    FILE_TYPE_CATEGORIES = {
        "images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".ico"],
        "documents": [".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".xls", ".xlsx", ".ppt", ".pptx"],
        "videos": [".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm"],
        "audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma"],
        "archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"],
        "code": [".py", ".js", ".java", ".c", ".cpp", ".h", ".cs", ".go", ".rs", ".php", ".html", ".css", ".json", ".xml"],
        "data": [".csv", ".sql", ".db", ".sqlite", ".parquet", ".feather"],
        "ebooks": [".epub", ".mobi", ".azw3", ".fb2"],
    }

    # 常见的临时文件模式
    TEMP_PATTERNS = [
        "*.tmp", "*.temp", "*.cache", "*.bak", "*.old", "*.log", "*~", "*.swp",
        ".DS_Store", "Thumbs.db", ".DS_Store?", "._*", "*.pyc", "*.pyo",
        "__pycache__", ".pytest_cache", ".mypy_cache", ".coverage",
        "*.egg-info", "*.dist-info", "node_modules/.cache", ".next/cache", ".cache",
    ]

    def __init__(
        self,
        agent_id: str = "file_manager",
        name: str = "文件管理器",
        description: str = "统一的文件管理操作接口"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建工作流"""
        workflow = StateGraph(dict)
        workflow.add_node("execute", self._execute_node)
        workflow.add_node("report", self._report_node)
        workflow.set_entry_point("execute")
        workflow.add_edge("execute", "report")
        workflow.add_edge("report", END)
        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "operation": "",
            "target_path": "",
            "source_path": "",
            "options": {},
            "status": "idle",
            "result": {},
            "errors": []
        }

    async def _execute_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行操作"""
        operation = state.get("operation", "")

        if operation == "organize":
            result = await self._organize(state)
        elif operation == "find_duplicates":
            result = await self._find_duplicates(state)
        elif operation == "backup":
            result = await self._backup(state)
        elif operation == "clean":
            result = await self._clean(state)
        elif operation == "archive":
            result = await self._archive(state)
        else:
            result = {"error": f"不支持的操作: {operation}"}
            state["status"] = "error"

        state["result"] = result
        if "error" not in result:
            state["status"] = "completed"
        return state

    async def _organize(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """整理文件"""
        source_path = state.get("source_path", "")
        target_path = state.get("target_path", source_path)
        options = state.get("options", {})

        organize_by = options.get("by", "type")  # type, date

        try:
            source = Path(source_path)
            if not source.exists():
                return {"error": f"源路径不存在: {source_path}"}

            files = [f for f in source.rglob("*") if f.is_file()]
            files_moved = 0

            for file_path in files:
                try:
                    file_obj = Path(file_path)
                    relative_path = file_obj.relative_to(source_path)

                    if organize_by == "type":
                        category = self._get_file_category(file_obj.suffix.lower())
                        target_dir = Path(target_path) / category
                    else:  # date
                        mtime = datetime.fromtimestamp(file_obj.stat().st_mtime)
                        target_dir = Path(target_path) / str(mtime.year) / f"{mtime.month:02d}"

                    target_dir.mkdir(parents=True, exist_ok=True)
                    target_file = target_dir / file_obj.name

                    if target_file.exists():
                        base, ext = file_obj.stem, file_obj.suffix
                        counter = 1
                        while target_file.exists():
                            target_file = target_dir / f"{base}_{counter}{ext}"
                            counter += 1

                    shutil.move(str(file_obj), str(target_file))
                    files_moved += 1
                except Exception as e:
                    state["errors"].append(f"移动失败 {file_path}: {str(e)}")

            return {"operation": "organize", "files_moved": files_moved}

        except Exception as e:
            return {"error": f"整理失败: {str(e)}"}

    async def _find_duplicates(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """查找重复文件"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        algorithm = options.get("algorithm", "md5")
        min_size = options.get("min_size", 0)
        delete_duplicates = options.get("delete", False)

        try:
            target = Path(target_path)
            if not target.exists():
                return {"error": f"目标路径不存在: {target_path}"}

            # 扫描文件
            files = []
            for file_path in target.rglob("*"):
                if file_path.is_file():
                    try:
                        size = file_path.stat().st_size
                        if size >= min_size:
                            files.append({"path": str(file_path), "size": size})
                    except (OSError, PermissionError):
                        continue

            # 按大小分组
            size_groups: Dict[int, List[Dict]] = {}
            for f in files:
                size_groups.setdefault(f["size"], []).append(f)

            # 计算哈希
            duplicate_groups = []
            for size, group in size_groups.items():
                if len(group) > 1:
                    hash_map: Dict[str, List[Dict]] = {}
                    for f in group:
                        try:
                            file_hash = await asyncio.to_thread(file_ops.get_hash, f["path"], algorithm)
                            hash_map.setdefault(file_hash, []).append(f)
                        except:
                            continue

                    for file_hash, dup_files in hash_map.items():
                        if len(dup_files) > 1:
                            duplicate_groups.append({
                                "hash": file_hash[:16],
                                "files": [f["path"] for f in dup_files],
                                "size": size
                            })

                            if delete_duplicates:
                                for f in dup_files[1:]:
                                    try:
                                        await file_ops.delete(f["path"])
                                    except:
                                        pass

            return {"operation": "find_duplicates", "duplicate_groups": duplicate_groups}

        except Exception as e:
            return {"error": f"查找失败: {str(e)}"}

    async def _backup(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """创建备份"""
        source_path = state.get("source_path", "")
        backup_path = state.get("target_path", "")
        options = state.get("options", {})

        backup_type = options.get("type", "full")  # full, incremental
        compress = options.get("compress", False)
        patterns = options.get("patterns", ["*"])

        try:
            source = Path(source_path)
            backup = Path(backup_path)

            if not source.exists():
                return {"error": f"源路径不存在: {source_path}"}

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_id = f"{backup_type}_{timestamp}"
            backup_dir = backup / backup_id
            backup_dir.mkdir(parents=True, exist_ok=True)

            files_count = 0
            for pattern in patterns:
                for file_path in source.rglob(pattern):
                    if file_path.is_file():
                        try:
                            relative_path = file_path.relative_to(source_path)
                            backup_file = backup_dir / relative_path
                            backup_file.parent.mkdir(parents=True, exist_ok=True)

                            if backup_type == "incremental":
                                latest_backup = self._find_latest_backup(backup)
                                if latest_backup:
                                    latest_file = latest_backup / relative_path
                                    if latest_file.exists():
                                        if file_path.stat().st_mtime <= latest_file.stat().st_mtime:
                                            continue

                            shutil.copy2(str(file_path), str(backup_file))
                            files_count += 1
                        except Exception as e:
                            state["errors"].append(f"备份失败 {file_path}: {str(e)}")

            if compress:
                shutil.make_archive(str(backup_dir), "zip", str(backup_dir))
                shutil.rmtree(backup_dir)
                backup_dir = Path(str(backup_dir) + ".zip")

            # 记录清单
            manifest_file = backup / "backup_manifest.json"
            manifest = {"backups": []}
            if manifest_file.exists():
                with open(manifest_file, "r", encoding="utf-8") as f:
                    manifest = json.load(f)

            manifest["backups"].append({
                "backup_id": backup_id,
                "timestamp": datetime.now().isoformat(),
                "source": source_path,
                "backup_dir": str(backup_dir),
                "files_count": files_count
            })

            with open(manifest_file, "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=2, ensure_ascii=False)

            return {"operation": "backup", "backup_id": backup_id, "files_count": files_count}

        except Exception as e:
            return {"error": f"备份失败: {str(e)}"}

    async def _clean(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """清理文件"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        patterns = options.get("patterns", self.TEMP_PATTERNS)
        older_than_days = options.get("older_than_days", 0)
        dry_run = options.get("dry_run", False)

        try:
            target = Path(target_path)
            if not target.exists():
                return {"error": f"目标路径不存在: {target_path}"}

            files_deleted = 0
            space_freed = 0
            current_time = datetime.now().timestamp()

            for pattern in patterns:
                for file_path in target.rglob(pattern):
                    try:
                        if older_than_days > 0:
                            file_age_days = (current_time - file_path.stat().st_mtime) / 86400
                            if file_age_days < older_than_days:
                                continue

                        size = file_path.stat().st_size
                        if dry_run:
                            files_deleted += 1
                            space_freed += size
                        else:
                            if await file_ops.delete(str(file_path)):
                                files_deleted += 1
                                space_freed += size
                    except Exception as e:
                        state["errors"].append(f"删除失败 {file_path}: {str(e)}")

            return {"operation": "clean", "files_deleted": files_deleted, "space_freed": space_freed}

        except Exception as e:
            return {"error": f"清理失败: {str(e)}"}

    async def _archive(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """归档文件"""
        source_path = state.get("source_path", "")
        archive_path = state.get("target_path", "")
        options = state.get("options", {})

        date_threshold_days = options.get("older_than_days", 30)

        try:
            source = Path(source_path)
            if not source.exists():
                return {"error": f"源路径不存在: {source_path}"}

            if not archive_path:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                archive_path = str(source.parent / f"archive_{timestamp}.zip")

            files_to_archive = []
            current_time = datetime.now().timestamp()

            for file_path in source.rglob("*"):
                if file_path.is_file():
                    try:
                        file_age_days = (current_time - file_path.stat().st_mtime) / 86400
                        if file_age_days >= date_threshold_days:
                            files_to_archive.append(file_path)
                    except:
                        continue

            with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in files_to_archive:
                    try:
                        relative_path = file_path.relative_to(source_path)
                        zipf.write(file_path, relative_path)
                    except Exception as e:
                        state["errors"].append(f"归档失败 {file_path}: {str(e)}")

            archive_size = Path(archive_path).stat().st_size

            return {"operation": "archive", "archive_path": archive_path, "files_count": len(files_to_archive), "size": archive_size}

        except Exception as e:
            return {"error": f"归档失败: {str(e)}"}

    def _get_file_category(self, extension: str) -> str:
        """获取文件类别"""
        for category, extensions in self.FILE_TYPE_CATEGORIES.items():
            if extension in extensions:
                return category
        return "other"

    def _find_latest_backup(self, backup_path: Path) -> Path:
        """查找最新备份"""
        manifest_file = backup_path / "backup_manifest.json"
        if manifest_file.exists():
            try:
                with open(manifest_file, "r", encoding="utf-8") as f:
                    manifest = json.load(f)
                if manifest.get("backups"):
                    backups = sorted(manifest["backups"], key=lambda x: x["timestamp"], reverse=True)
                    return Path(backups[0]["backup_dir"])
            except:
                pass
        return None

    async def _report_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """生成报告"""
        result = state.get("result", {})
        operation = state.get("operation", "")

        print(f"\n{'=' * 60}")
        print(f"文件管理报告 - {operation}")
        print(f"{'=' * 60}")

        if operation == "organize":
            print(f"移动文件: {result.get('files_moved', 0)}")
        elif operation == "find_duplicates":
            groups = result.get('duplicate_groups', [])
            print(f"重复组数: {len(groups)}")
            for i, group in enumerate(groups[:5], 1):
                print(f"  [{i}] {group['hash']} - {len(group['files'])} 个文件")
        elif operation == "backup":
            print(f"备份ID: {result.get('backup_id')}")
            print(f"文件数量: {result.get('files_count', 0)}")
        elif operation == "clean":
            print(f"删除文件: {result.get('files_deleted', 0)}")
            print(f"释放空间: {self._format_size(result.get('space_freed', 0))}")
        elif operation == "archive":
            print(f"归档路径: {result.get('archive_path')}")
            print(f"文件数量: {result.get('files_count', 0)}")
            print(f"归档大小: {self._format_size(result.get('size', 0))}")

        if state.get("errors"):
            print(f"\n错误: {len(state['errors'])}")

        print(f"{'=' * 60}\n")

        return state

    def _format_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"

    async def execute(
        self,
        input_data: Dict[str, Any],
        config = None
    ) -> Dict[str, Any]:
        """
        执行文件管理操作

        Args:
            input_data: 包含 operation 和相应参数的字典
            operation: 操作类型 (organize, find_duplicates, backup, clean, archive)
            source_path: 源路径（用于 organize, backup, archive）
            target_path: 目标路径（用于所有操作）
            options: 操作特定的选项

        Returns:
            操作结果
        """
        return await super().execute(input_data, config)
