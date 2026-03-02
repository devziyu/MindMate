"""
图片编辑器智能体

统一的图片处理工具，支持批量缩放、格式转换、压缩优化、水印添加和缩略图生成。
"""
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import logging

from langgraph.graph import StateGraph, END
from PIL import Image, ImageDraw, ImageFont

from agents.core.base import BaseAgent, AgentType

logger = logging.getLogger(__name__)


class ImageEditorAgent(BaseAgent):
    """
    图片编辑器智能体

    支持：
    - 批量缩放（按宽度、高度、比例）
    - 格式转换（JPG、PNG、WEBP等）
    - 压缩优化（质量调整、体积优化）
    - 水印添加（文本水印、图片水印）
    - 缩略图生成
    """

    # 支持的操作类型
    OPERATIONS = {
        "resize": "图片缩放",
        "convert": "格式转换",
        "compress": "图片压缩",
        "add_watermark": "添加水印",
        "generate_thumbnail": "生成缩略图",
        "batch_process": "批量处理"
    }

    def __init__(self):
        super().__init__(
            agent_id="image_editor",
            name="图片编辑器",
            description="统一的图片处理工具，支持缩放、转换、压缩、水印和缩略图",
            agent_type=AgentType.CUSTOM,
            version="1.0.0"
        )

    def build_graph(self) -> StateGraph:
        """构建工作流图"""
        workflow = StateGraph(dict)

        workflow.add_node("validate_input", self._validate_input)
        workflow.add_node("prepare_images", self._prepare_images)
        workflow.add_node("execute_operation", self._execute_operation)
        workflow.add_node("save_results", self._save_results)

        workflow.set_entry_point("validate_input")
        workflow.add_edge("validate_input", "prepare_images")
        workflow.add_edge("prepare_images", "execute_operation")
        workflow.add_edge("execute_operation", "save_results")
        workflow.add_edge("save_results", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        """获取初始状态"""
        return {
            "success": False,
            "message": "",
            "error": None,
            "operation": None,
            "operation_data": {},
            "results": [],
            "total_processed": 0,
            "total_failed": 0,
            "statistics": {}
        }

    async def _validate_input(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """验证输入参数"""
        try:
            operation = state.get("operation")
            if not operation:
                return {**state, "error": "缺少operation参数"}

            if operation not in self.OPERATIONS:
                return {
                    **state,
                    "error": f"不支持的操作: {operation}，支持的操作: {list(self.OPERATIONS.keys())}"
                }

            operation_data = state.get("operation_data", {})
            image_paths = operation_data.get("images", [])

            if not image_paths:
                return {**state, "error": "缺少图片路径"}

            return {**state, "success": True}

        except Exception as e:
            logger.error(f"输入验证失败: {e}")
            return {**state, "error": f"输入验证失败: {str(e)}"}

    async def _prepare_images(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """准备图片列表"""
        try:
            if state.get("error"):
                return state

            operation_data = state["operation_data"]
            image_paths = operation_data["images"]

            # 处理通配符
            expanded_paths = []
            for path in image_paths:
                path_obj = Path(path)
                if path_obj.exists() and path_obj.is_file():
                    expanded_paths.append(str(path_obj.absolute()))
                elif "*" in path or "?" in path:
                    parent_dir = path_obj.parent or Path(".")
                    pattern = path_obj.name
                    matches = list(parent_dir.glob(pattern))
                    expanded_paths.extend([str(m.absolute()) for m in matches])
                else:
                    logger.warning(f"图片不存在: {path}")

            if not expanded_paths:
                return {**state, "error": "未找到有效的图片文件"}

            state["image_paths"] = expanded_paths
            return state

        except Exception as e:
            logger.error(f"准备图片失败: {e}")
            return {**state, "error": f"准备图片失败: {str(e)}"}

    async def _execute_operation(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行具体操作"""
        try:
            if state.get("error"):
                return state

            operation = state["operation"]
            operation_data = state.get("operation_data", {})
            image_paths = state["image_paths"]

            # 路由到具体的处理方法
            operation_handlers = {
                "resize": self._handle_resize,
                "convert": self._handle_convert,
                "compress": self._handle_compress,
                "add_watermark": self._handle_add_watermark,
                "generate_thumbnail": self._handle_generate_thumbnail,
                "batch_process": self._handle_batch_process
            }

            handler = operation_handlers.get(operation)
            if not handler:
                return {**state, "error": f"未找到操作处理器: {operation}"}

            results = await handler(image_paths, operation_data)

            state["results"] = results
            state["total_processed"] = sum(1 for r in results if r.get("success"))
            state["total_failed"] = sum(1 for r in results if not r.get("success"))

            return state

        except Exception as e:
            logger.error(f"执行操作失败: {e}")
            return {**state, "error": f"执行操作失败: {str(e)}"}

    async def _save_results(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """保存结果"""
        if state.get("error"):
            return state

        total_processed = state["total_processed"]
        total_failed = state["total_failed"]

        message = f"图片处理完成: {total_processed} 成功, {total_failed} 失败"

        return {
            **state,
            "success": total_processed > 0,
            "message": message,
            "statistics": {
                "total_images": len(state.get("image_paths", [])),
                "processed": total_processed,
                "failed": total_failed,
                "timestamp": datetime.now().isoformat()
            }
        }

    # ==================== 图片缩放 ====================

    async def _handle_resize(
        self,
        image_paths: List[str],
        data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """处理图片缩放"""
        try:
            width = data.get("width")
            height = data.get("height")
            scale = data.get("scale")
            maintain_aspect = data.get("maintain_aspect", True)
            resample = data.get("resample", "LANCZOS")
            output_dir = data.get("output_dir")
            suffix = data.get("suffix", "_resized")

            if not any([width, height, scale]):
                return [{"success": False, "error": "必须指定width、height或scale之一"}]

            resample_map = {
                "NEAREST": Image.Resampling.NEAREST,
                "BOX": Image.Resampling.BOX,
                "BILINEAR": Image.Resampling.BILINEAR,
                "HAMMING": Image.Resampling.HAMMING,
                "BICUBIC": Image.Resampling.BICUBIC,
                "LANCZOS": Image.Resampling.LANCZOS
            }
            resample_method = resample_map.get(resample, Image.Resampling.LANCZOS)

            results = []
            concurrency = data.get("concurrency", 5)
            semaphore = asyncio.Semaphore(concurrency)

            async def resize_one(image_path: str) -> Dict[str, Any]:
                async with semaphore:
                    try:
                        return await self._resize_single(
                            image_path, width, height, scale,
                            maintain_aspect, resample_method,
                            output_dir, suffix
                        )
                    except Exception as e:
                        logger.error(f"缩放失败 {image_path}: {e}")
                        return {"success": False, "path": image_path, "error": str(e)}

            tasks = [resize_one(path) for path in image_paths]
            results = await asyncio.gather(*tasks)

            return results

        except Exception as e:
            logger.error(f"批量缩放失败: {e}")
            return [{"success": False, "error": str(e)}]

    async def _resize_single(
        self,
        image_path: str,
        width: Optional[int],
        height: Optional[int],
        scale: Optional[float],
        maintain_aspect: bool,
        resample_method: Any,
        output_dir: Optional[str],
        suffix: str
    ) -> Dict[str, Any]:
        """缩放单张图片"""
        # 打开图片
        img = await asyncio.to_thread(Image.open, image_path)
        original_size = img.size

        # 计算新尺寸
        new_size = self._calculate_new_size(
            original_size, width, height, scale, maintain_aspect
        )

        # 缩放
        resized_img = await asyncio.to_thread(
            img.resize, new_size, resample_method
        )

        # 保存路径
        path_obj = Path(image_path)
        if output_dir:
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / f"{path_obj.stem}{suffix}{path_obj.suffix}"
        else:
            output_path = path_obj.parent / f"{path_obj.stem}{suffix}{path_obj.suffix}"

        # 保存
        await asyncio.to_thread(resized_img.save, str(output_path))

        return {
            "success": True,
            "original_path": image_path,
            "output_path": str(output_path),
            "original_size": original_size,
            "new_size": new_size
        }

    def _calculate_new_size(
        self,
        original_size: Tuple[int, int],
        width: Optional[int],
        height: Optional[int],
        scale: Optional[float],
        maintain_aspect: bool
    ) -> Tuple[int, int]:
        """计算新尺寸"""
        orig_width, orig_height = original_size

        if scale:
            return (int(orig_width * scale), int(orig_height * scale))

        if width and not height:
            if maintain_aspect:
                ratio = width / orig_width
                return (width, int(orig_height * ratio))
            return (width, orig_height)

        if height and not width:
            if maintain_aspect:
                ratio = height / orig_height
                return (int(orig_width * ratio), height)
            return (orig_width, height)

        if width and height:
            if maintain_aspect:
                ratio = min(width / orig_width, height / orig_height)
                return (int(orig_width * ratio), int(orig_height * ratio))
            return (width, height)

        return original_size

    # ==================== 格式转换 ====================

    async def _handle_convert(
        self,
        image_paths: List[str],
        data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """处理格式转换"""
        try:
            target_format = data.get("format", "PNG").upper()
            output_dir = data.get("output_dir")
            keep_original = data.get("keep_original", True)

            results = []

            for image_path in image_paths:
                try:
                    img = await asyncio.to_thread(Image.open, image_path)

                    # 转换格式（如果是RGBA转换为RGB）
                    if target_format in ["JPEG", "JPG"] and img.mode == "RGBA":
                        # 创建白色背景
                        background = Image.new("RGB", img.size, (255, 255, 255))
                        background.paste(img, mask=img.split()[3])
                        img = background

                    # 保存路径
                    path_obj = Path(image_path)
                    if output_dir:
                        output_dir = Path(output_dir)
                        output_dir.mkdir(parents=True, exist_ok=True)
                        output_path = output_dir / f"{path_obj.stem}.{target_format.lower()}"
                    else:
                        output_path = path_obj.parent / f"{path_obj.stem}.{target_format.lower()}"

                    # 保存
                    await asyncio.to_thread(img.save, str(output_path), target_format)

                    # 删除原文件（如果需要）
                    if not keep_original:
                        Path(image_path).unlink()

                    results.append({
                        "success": True,
                        "original_path": image_path,
                        "output_path": str(output_path),
                        "original_format": path_obj.suffix,
                        "target_format": target_format
                    })

                except Exception as e:
                    logger.error(f"转换失败 {image_path}: {e}")
                    results.append({"success": False, "path": image_path, "error": str(e)})

            return results

        except Exception as e:
            logger.error(f"格式转换失败: {e}")
            return [{"success": False, "error": str(e)}]

    # ==================== 图片压缩 ====================

    async def _handle_compress(
        self,
        image_paths: List[str],
        data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """处理图片压缩"""
        try:
            quality = data.get("quality", 85)
            max_size = data.get("max_size")  # KB
            output_dir = data.get("output_dir")
            suffix = data.get("suffix", "_compressed")

            results = []

            for image_path in image_paths:
                try:
                    img = await asyncio.to_thread(Image.open, image_path)
                    path_obj = Path(image_path)

                    # 保存路径
                    if output_dir:
                        output_dir = Path(output_dir)
                        output_dir.mkdir(parents=True, exist_ok=True)
                        output_path = output_dir / f"{path_obj.stem}{suffix}{path_obj.suffix}"
                    else:
                        output_path = path_obj.parent / f"{path_obj.stem}{suffix}{path_obj.suffix}"

                    # 保存并压缩
                    await asyncio.to_thread(
                        img.save,
                        str(output_path),
                        quality=quality,
                        optimize=True
                    )

                    # 如果指定了最大文件大小，进行调整
                    if max_size:
                        output_size = output_path.stat().st_size / 1024  # KB
                        if output_size > max_size:
                            # 逐步降低质量
                            for q in range(quality - 1, 10, -5):
                                await asyncio.to_thread(
                                    img.save,
                                    str(output_path),
                                    quality=q,
                                    optimize=True
                                )
                                if output_path.stat().st_size / 1024 <= max_size:
                                    break

                    results.append({
                        "success": True,
                        "original_path": image_path,
                        "output_path": str(output_path),
                        "original_size": f"{path_obj.stat().st_size / 1024:.2f} KB",
                        "compressed_size": f"{output_path.stat().st_size / 1024:.2f} KB"
                    })

                except Exception as e:
                    logger.error(f"压缩失败 {image_path}: {e}")
                    results.append({"success": False, "path": image_path, "error": str(e)})

            return results

        except Exception as e:
            logger.error(f"图片压缩失败: {e}")
            return [{"success": False, "error": str(e)}]

    # ==================== 添加水印 ====================

    async def _handle_add_watermark(
        self,
        image_paths: List[str],
        data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """处理添加水印"""
        try:
            watermark_type = data.get("type", "text")  # text 或 image
            output_dir = data.get("output_dir")
            suffix = data.get("suffix", "_watermarked")

            results = []

            for image_path in image_paths:
                try:
                    img = await asyncio.to_thread(Image.open, image_path)
                    path_obj = Path(image_path)

                    if watermark_type == "text":
                        # 文本水印
                        text = data.get("text", "Watermark")
                        position = data.get("position", "bottom-right")
                        opacity = data.get("opacity", 128)
                        font_size = data.get("font_size", 36)
                        color = data.get("color", (255, 255, 255))

                        img = await asyncio.to_thread(
                            self._add_text_watermark,
                            img, text, position, opacity, font_size, color
                        )

                    elif watermark_type == "image":
                        # 图片水印
                        watermark_path = data.get("watermark_path")
                        if not watermark_path or not Path(watermark_path).exists():
                            results.append({"success": False, "path": image_path, "error": "水印图片不存在"})
                            continue

                        position = data.get("position", "bottom-right")
                        opacity = data.get("opacity", 128)

                        watermark = await asyncio.to_thread(Image.open, watermark_path)
                        img = await asyncio.to_thread(
                            self._add_image_watermark,
                            img, watermark, position, opacity
                        )

                    # 保存
                    if output_dir:
                        output_dir = Path(output_dir)
                        output_dir.mkdir(parents=True, exist_ok=True)
                        output_path = output_dir / f"{path_obj.stem}{suffix}{path_obj.suffix}"
                    else:
                        output_path = path_obj.parent / f"{path_obj.stem}{suffix}{path_obj.suffix}"

                    await asyncio.to_thread(img.save, str(output_path))

                    results.append({
                        "success": True,
                        "original_path": image_path,
                        "output_path": str(output_path)
                    })

                except Exception as e:
                    logger.error(f"添加水印失败 {image_path}: {e}")
                    results.append({"success": False, "path": image_path, "error": str(e)})

            return results

        except Exception as e:
            logger.error(f"添加水印失败: {e}")
            return [{"success": False, "error": str(e)}]

    def _add_text_watermark(
        self,
        img: Image.Image,
        text: str,
        position: str,
        opacity: int,
        font_size: int,
        color: Tuple[int, int, int]
    ) -> Image.Image:
        """添加文本水印"""
        # 创建透明图层
        overlay = Image.new("RGBA", img.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)

        # 尝试加载字体
        try:
            font = ImageFont.truetype("arial.ttf", font_size)
        except:
            font = ImageFont.load_default()

        # 计算位置
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        x, y = self._calculate_watermark_position(
            img.size, (text_width, text_height), position
        )

        # 绘制文本
        draw.text((x, y), text, font=font, fill=(*color, opacity))

        # 合并图层
        img = img.convert("RGBA")
        img = Image.alpha_composite(img, overlay)
        return img.convert("RGB")

    def _add_image_watermark(
        self,
        img: Image.Image,
        watermark: Image.Image,
        position: str,
        opacity: int
    ) -> Image.Image:
        """添加图片水印"""
        # 调整水印大小
        wm_max_size = (img.size[0] // 4, img.size[1] // 4)
        watermark.thumbnail(wm_max_size, Image.Resampling.LANCZOS)

        # 设置透明度
        if watermark.mode != "RGBA":
            watermark = watermark.convert("RGBA")

        # 调整透明度
        watermark_alpha = watermark.split()[3]
        watermark_alpha = watermark_alpha.point(lambda p: p * opacity // 255)
        watermark.putalpha(watermark_alpha)

        # 计算位置
        x, y = self._calculate_watermark_position(
            img.size, watermark.size, position
        )

        # 合并
        img = img.convert("RGBA")
        img.paste(watermark, (x, y), watermark)
        return img.convert("RGB")

    def _calculate_watermark_position(
        self,
        img_size: Tuple[int, int],
        wm_size: Tuple[int, int],
        position: str
    ) -> Tuple[int, int]:
        """计算水印位置"""
        img_width, img_height = img_size
        wm_width, wm_height = wm_size

        positions = {
            "top-left": (10, 10),
            "top-right": (img_width - wm_width - 10, 10),
            "bottom-left": (10, img_height - wm_height - 10),
            "bottom-right": (img_width - wm_width - 10, img_height - wm_height - 10),
            "center": (
                (img_width - wm_width) // 2,
                (img_height - wm_height) // 2
            )
        }

        return positions.get(position, positions["bottom-right"])

    # ==================== 生成缩略图 ====================

    async def _handle_generate_thumbnail(
        self,
        image_paths: List[str],
        data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """处理生成缩略图"""
        try:
            size = data.get("size", (128, 128))
            output_dir = data.get("output_dir")
            suffix = data.get("suffix", "_thumb")

            results = []

            for image_path in image_paths:
                try:
                    img = await asyncio.to_thread(Image.open, image_path)
                    path_obj = Path(image_path)

                    # 生成缩略图
                    img.thumbnail(size, Image.Resampling.LANCZOS)

                    # 保存路径
                    if output_dir:
                        output_dir = Path(output_dir)
                        output_dir.mkdir(parents=True, exist_ok=True)
                        output_path = output_dir / f"{path_obj.stem}{suffix}{path_obj.suffix}"
                    else:
                        output_path = path_obj.parent / f"{path_obj.stem}{suffix}{path_obj.suffix}"

                    await asyncio.to_thread(img.save, str(output_path))

                    results.append({
                        "success": True,
                        "original_path": image_path,
                        "output_path": str(output_path),
                        "thumbnail_size": img.size
                    })

                except Exception as e:
                    logger.error(f"生成缩略图失败 {image_path}: {e}")
                    results.append({"success": False, "path": image_path, "error": str(e)})

            return results

        except Exception as e:
            logger.error(f"生成缩略图失败: {e}")
            return [{"success": False, "error": str(e)}]

    # ==================== 批量处理 ====================

    async def _handle_batch_process(
        self,
        image_paths: List[str],
        data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """处理批量操作"""
        try:
            operations = data.get("operations", [])
            if not operations:
                return [{"success": False, "error": "缺少操作列表"}]

            results = []

            for image_path in image_paths:
                try:
                    img = await asyncio.to_thread(Image.open, image_path)
                    path_obj = Path(image_path)

                    # 依次执行操作
                    for op in operations:
                        op_type = op.get("type")
                        op_params = op.get("params", {})

                        if op_type == "resize":
                            new_size = self._calculate_new_size(
                                img.size,
                                op_params.get("width"),
                                op_params.get("height"),
                                op_params.get("scale"),
                                op_params.get("maintain_aspect", True)
                            )
                            img = await asyncio.to_thread(
                                img.resize,
                                new_size,
                                Image.Resampling.LANCZOS
                            )

                        elif op_type == "rotate":
                            angle = op_params.get("angle", 0)
                            img = await asyncio.to_thread(img.rotate, angle)

                        elif op_type == "crop":
                            box = op_params.get("box")
                            if box:
                                img = await asyncio.to_thread(img.crop, box)

                        elif op_type == "add_watermark":
                            if op_params.get("type") == "text":
                                img = await asyncio.to_thread(
                                    self._add_text_watermark,
                                    img,
                                    op_params.get("text", "Watermark"),
                                    op_params.get("position", "bottom-right"),
                                    op_params.get("opacity", 128),
                                    op_params.get("font_size", 36),
                                    op_params.get("color", (255, 255, 255))
                                )

                    # 保存
                    output_dir = data.get("output_dir")
                    suffix = data.get("suffix", "_processed")

                    if output_dir:
                        output_dir = Path(output_dir)
                        output_dir.mkdir(parents=True, exist_ok=True)
                        output_path = output_dir / f"{path_obj.stem}{suffix}{path_obj.suffix}"
                    else:
                        output_path = path_obj.parent / f"{path_obj.stem}{suffix}{path_obj.suffix}"

                    await asyncio.to_thread(img.save, str(output_path))

                    results.append({
                        "success": True,
                        "original_path": image_path,
                        "output_path": str(output_path),
                        "operations_applied": len(operations)
                    })

                except Exception as e:
                    logger.error(f"批量处理失败 {image_path}: {e}")
                    results.append({"success": False, "path": image_path, "error": str(e)})

            return results

        except Exception as e:
            logger.error(f"批量处理失败: {e}")
            return [{"success": False, "error": str(e)}]
