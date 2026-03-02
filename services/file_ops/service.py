"""
文件操作服务
提供统一的文件读写、搜索、移动等接口
"""
import os
import shutil
import hashlib
from pathlib import Path
from typing import List, Optional, Dict, Any, Iterator
import fnmatch
import asyncio
from aiofiles import open as aio_open


class FileOpsService:
    """文件操作服务"""

    def __init__(self):
        self.base_path: Path = Path.cwd()

    async def read(self, file_path: str, encoding: str = "utf-8") -> str:
        """异步读取文件内容"""
        async with aio_open(file_path, "r", encoding=encoding) as f:
            return await f.read()

    async def write(self, file_path: str, content: str, encoding: str = "utf-8") -> None:
        """异步写入文件内容"""
        # 确保目录存在
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        async with aio_open(file_path, "w", encoding=encoding) as f:
            await f.write(content)

    def read_sync(self, file_path: str, encoding: str = "utf-8") -> str:
        """同步读取文件内容"""
        with open(file_path, "r", encoding=encoding) as f:
            return f.read()

    def write_sync(self, file_path: str, content: str, encoding: str = "utf-8") -> None:
        """同步写入文件内容"""
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, "w", encoding=encoding) as f:
            f.write(content)

    def list_directory(self, path: str, pattern: Optional[str] = None) -> List[Path]:
        """列出目录内容"""
        dir_path = Path(path)
        if not dir_path.exists():
            return []
        if pattern:
            return list(dir_path.glob(pattern))
        return list(dir_path.iterdir())

    def list_recursive(self, path: str, pattern: str = "*", exclude: Optional[List[str]] = None) -> List[Path]:
        """递归列出目录内容"""
        exclude = exclude or []
        result = []
        for item in Path(path).rglob(pattern):
            if not any(item.match(ex) for ex in exclude):
                result.append(item)
        return result

    async def search_content(
        self,
        directory: str,
        query: str,
        file_pattern: str = "*",
        case_sensitive: bool = False
    ) -> List[Dict[str, Any]]:
        """在文件内容中搜索"""
        results = []
        search_query = query if case_sensitive else query.lower()

        for file_path in Path(directory).rglob(file_pattern):
            if file_path.is_file():
                try:
                    content = await self.read(str(file_path))
                    search_content = content if case_sensitive else content.lower()

                    if search_query in search_content:
                        lines = content.split("\n")
                        matches = [
                            {"line_num": i, "line": lines[i]}
                            for i, line in enumerate(lines)
                            if search_query in (line if case_sensitive else line.lower())
                        ]

                        results.append({
                            "file": str(file_path),
                            "matches": matches,
                            "match_count": len(matches)
                        })
                except (UnicodeDecodeError, PermissionError):
                    continue

        return sorted(results, key=lambda x: x["match_count"], reverse=True)

    def search_name(self, directory: str, pattern: str) -> List[Path]:
        """按文件名搜索"""
        return [p for p in Path(directory).rglob("*") if fnmatch.fnmatch(p.name, pattern)]

    async def delete(self, file_path: str) -> bool:
        """删除文件或目录"""
        try:
            path = Path(file_path)
            if path.is_file():
                path.unlink()
            elif path.is_dir():
                shutil.rmtree(path)
            return True
        except Exception as e:
            print(f"删除失败: {e}")
            return False

    async def move(self, src: str, dst: str) -> bool:
        """移动文件或目录"""
        try:
            Path(dst).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(src, dst)
            return True
        except Exception as e:
            print(f"移动失败: {e}")
            return False

    async def copy(self, src: str, dst: str) -> bool:
        """复制文件或目录"""
        try:
            Path(dst).parent.mkdir(parents=True, exist_ok=True)
            src_path = Path(src)
            if src_path.is_file():
                shutil.copy2(src, dst)
            elif src_path.is_dir():
                shutil.copytree(src, dst, dirs_exist_ok=True)
            return True
        except Exception as e:
            print(f"复制失败: {e}")
            return False

    def get_hash(self, file_path: str, algorithm: str = "md5") -> str:
        """计算文件哈希值"""
        hash_func = hashlib.new(algorithm)
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_func.update(chunk)
        return hash_func.hexdigest()

    def find_duplicates(self, directory: str) -> Dict[str, List[str]]:
        """查找重复文件（通过哈希值）"""
        hash_map: Dict[str, List[str]] = {}
        for file_path in Path(directory).rglob("*"):
            if file_path.is_file():
                try:
                    file_hash = self.get_hash(str(file_path))
                    if file_hash not in hash_map:
                        hash_map[file_hash] = []
                    hash_map[file_hash].append(str(file_path))
                except (OSError, PermissionError):
                    continue

        return {h: files for h, files in hash_map.items() if len(files) > 1}

    def get_file_info(self, file_path: str) -> Dict[str, Any]:
        """获取文件信息"""
        path = Path(file_path)
        if not path.exists():
            return {"exists": False}

        stat = path.stat()
        return {
            "exists": True,
            "name": path.name,
            "size": stat.st_size,
            "modified": stat.st_mtime,
            "is_file": path.is_file(),
            "is_dir": path.is_dir(),
            "extension": path.suffix,
            "absolute_path": str(path.absolute())
        }

    def ensure_dir(self, directory: str) -> Path:
        """确保目录存在"""
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        return path


# 全局实例
file_ops = FileOpsService()
