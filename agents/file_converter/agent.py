"""
文件转换器智能体

合并了以下智能体的功能：
- batch_rename: 批量重命名
- file_converter: 格式转换

支持的操作：
- rename: 批量重命名文件
- convert_image: 图像格式转换
- convert_encoding: 文本编码转换
"""
from typing import Dict, Any, List
from datetime import datetime
from pathlib import Path
from langgraph.graph import StateGraph, END
import asyncio
import re

from agents.core import BaseAgent, AgentType
from services.file_ops.service import file_ops


class FileConverterAgent(BaseAgent):
    """
    文件转换器智能体

    提供文件重命名和格式转换功能。
    """

    # 支持的图像格式
    IMAGE_FORMATS = [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tiff"]

    # 支持的文本编码
    TEXT_ENCODINGS = ["utf-8", "utf-16", "utf-32", "gbk", "gb2312", "big5", "ascii", "latin-1"]

    def __init__(
        self,
        agent_id: str = "file_converter",
        name: str = "文件转换器",
        description: str = "文件重命名和格式转换"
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
            "options": {},
            "status": "idle",
            "result": {},
            "errors": []
        }

    async def _execute_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行操作"""
        operation = state.get("operation", "")

        if operation == "rename":
            result = await self._rename(state)
        elif operation == "convert_image":
            result = await self._convert_image(state)
        elif operation == "convert_encoding":
            result = await self._convert_encoding(state)
        else:
            result = {"error": f"不支持的操作: {operation}"}
            state["status"] = "error"

        state["result"] = result
        if "error" not in result:
            state["status"] = "completed"
        return state

    async def _rename(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """批量重命名"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        pattern = options.get("pattern", "*")
        rename_mode = options.get("mode", "template")  # template, regex, replace, case
        template = options.get("template", "file_{n:03d}{ext}")
        search = options.get("search", "")
        replace = options.get("replace", "")
        case_mode = options.get("case_mode", "lower")
        start_number = options.get("start_number", 1)
        dry_run = options.get("dry_run", True)

        try:
            target = Path(target_path)
            if not target.exists():
                return {"error": f"目标路径不存在: {target_path}"}

            files = sorted(target.glob(pattern))
            files = [f for f in files if f.is_file()]

            files_renamed = 0
            rename_plan = []

            for i, file_path in enumerate(files, start=start_number):
                old_name = file_path.name
                new_name = self._generate_new_name(old_name, rename_mode, {
                    "template": template,
                    "search": search,
                    "replace": replace,
                    "case_mode": case_mode
                }, i - start_number + 1)

                if old_name == new_name:
                    continue

                new_path = file_path.parent / new_name

                rename_plan.append({
                    "old": old_name,
                    "new": new_name,
                    "index": i
                })

                if not dry_run:
                    if new_path.exists():
                        state["errors"].append(f"目标文件已存在: {new_name}")
                        continue

                    try:
                        await file_ops.move(str(file_path), str(new_path))
                        files_renamed += 1
                    except Exception as e:
                        state["errors"].append(f"重命名失败 {old_name}: {str(e)}")

            return {
                "operation": "rename",
                "total": len(files),
                "renamed": files_renamed if not dry_run else len(rename_plan),
                "dry_run": dry_run
            }

        except Exception as e:
            return {"error": f"重命名失败: {str(e)}"}

    def _generate_new_name(self, old_name: str, mode: str, options: Dict, index: int) -> str:
        """生成新文件名"""
        name_part = Path(old_name).stem
        extension = Path(old_name).suffix

        if mode == "template":
            return options["template"].format(n=index, name=name_part, ext=extension)
        elif mode == "regex":
            try:
                new_name = re.sub(options["search"], options["replace"], name_part)
                return f"{new_name}{extension}"
            except re.error:
                return old_name
        elif mode == "replace":
            new_name = name_part.replace(options["search"], options["replace"])
            return f"{new_name}{extension}"
        elif mode == "case":
            case_mode = options["case_mode"]
            if case_mode == "lower":
                new_name = name_part.lower()
            elif case_mode == "upper":
                new_name = name_part.upper()
            elif case_mode == "title":
                new_name = name_part.title()
            elif case_mode == "capitalize":
                new_name = name_part.capitalize()
            else:
                new_name = name_part
            return f"{new_name}{extension}"

        return old_name

    async def _convert_image(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """图像格式转换"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        source_format = options.get("source_format", "")
        target_format = options.get("target_format", "png")
        output_path = options.get("output_path", "")
        keep_original = options.get("keep_original", True)
        quality = options.get("quality", 95)

        try:
            target = Path(target_path)
            if not target.exists():
                return {"error": f"目标路径不存在: {target_path}"}

            # 规范化格式
            if not target_format.startswith("."):
                target_format = f".{target_format}"

            # 扫描源文件
            if source_format:
                if not source_format.startswith("."):
                    source_format = f".{source_format}"
                files = list(target.glob(f"*{source_format}"))
            else:
                files = []
                for ext in self.IMAGE_FORMATS:
                    files.extend(target.glob(f"*{ext}"))

            files = [f for f in files if f.is_file()]

            # 尝试导入Pillow
            try:
                from PIL import Image
            except ImportError:
                return {"error": "需要安装 Pillow 库: pip install Pillow"}

            files_converted = 0
            semaphore = asyncio.Semaphore(5)

            async def convert_single(file_path: Path) -> bool:
                async with semaphore:
                    try:
                        if output_path:
                            out_dir = Path(output_path)
                        else:
                            out_dir = file_path.parent

                        out_dir.mkdir(parents=True, exist_ok=True)
                        output_file = out_dir / f"{file_path.stem}{target_format}"

                        await asyncio.to_thread(self._convert_image_file, file_path, output_file, quality)

                        if not keep_original:
                            await file_ops.delete(str(file_path))

                        return True
                    except Exception as e:
                        state["errors"].append(f"转换失败 {file_path}: {str(e)}")
                        return False

            tasks = [convert_single(f) for f in files]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            files_converted = sum(1 for r in results if r is True)

            return {
                "operation": "convert_image",
                "total": len(files),
                "converted": files_converted
            }

        except Exception as e:
            return {"error": f"转换失败: {str(e)}"}

    def _convert_image_file(self, source: Path, target: Path, quality: int) -> None:
        """转换单个图像文件"""
        from PIL import Image

        img = Image.open(source)
        save_kwargs = {}
        if target.suffix.lower() in [".jpg", ".jpeg"]:
            save_kwargs["quality"] = quality
            save_kwargs["optimize"] = True

        img.save(target, **save_kwargs)

    async def _convert_encoding(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """文本编码转换"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        source_encoding = options.get("source_encoding", "auto")
        target_encoding = options.get("target_encoding", "utf-8")
        output_path = options.get("output_path", "")

        try:
            target = Path(target_path)
            if not target.exists():
                return {"error": f"目标路径不存在: {target_path}"}

            # 文本文件扩展名
            text_extensions = [".txt", ".csv", ".json", ".xml", ".md", ".py", ".js", ".html", ".css"]

            files = []
            for ext in text_extensions:
                files.extend(target.glob(f"*{ext}"))
            files = [f for f in files if f.is_file()]

            files_converted = 0

            for file_path in files:
                try:
                    # 尝试读取文件
                    content = None
                    if source_encoding == "auto":
                        for enc in ["utf-8", "gbk", "gb2312", "latin-1"]:
                            try:
                                content = await file_ops.read(str(file_path), encoding=enc)
                                break
                            except:
                                continue
                    else:
                        content = await file_ops.read(str(file_path), encoding=source_encoding)

                    if content is None:
                        state["errors"].append(f"无法读取文件: {file_path}")
                        continue

                    # 确定输出路径
                    if output_path:
                        out_dir = Path(output_path)
                    else:
                        out_dir = file_path.parent

                    out_dir.mkdir(parents=True, exist_ok=True)
                    output_file = out_dir / file_path.name

                    # 写入新编码
                    await file_ops.write(str(output_file), content, encoding=target_encoding)
                    files_converted += 1

                except Exception as e:
                    state["errors"].append(f"转换失败 {file_path}: {str(e)}")

            return {
                "operation": "convert_encoding",
                "total": len(files),
                "converted": files_converted
            }

        except Exception as e:
            return {"error": f"转换失败: {str(e)}"}

    async def _report_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """生成报告"""
        result = state.get("result", {})
        operation = state.get("operation", "")

        print(f"\n{'=' * 60}")
        print(f"文件转换报告 - {operation}")
        print(f"{'=' * 60}")

        if operation == "rename":
            print(f"扫描文件: {result.get('total', 0)}")
            print(f"重命名文件: {result.get('renamed', 0)}")
            if result.get('dry_run'):
                print(f"模式: 预览（未实际执行）")
        elif operation == "convert_image":
            print(f"扫描文件: {result.get('total', 0)}")
            print(f"转换成功: {result.get('converted', 0)}")
        elif operation == "convert_encoding":
            print(f"扫描文件: {result.get('total', 0)}")
            print(f"转换成功: {result.get('converted', 0)}")

        if state.get("errors"):
            print(f"\n错误: {len(state['errors'])}")

        print(f"{'=' * 60}\n")

        return state
