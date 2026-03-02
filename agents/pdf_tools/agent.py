"""
PDF工具集智能体

统一的PDF处理工具，支持合并、分割和提取操作。
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path
import os

from langgraph.graph import StateGraph, END

from agents.core.base import BaseAgent, AgentType, workflow_node


class PDFToolsAgent(BaseAgent):
    """
    PDF工具集智能体

    支持的操作：
    - merge: 合并多个PDF文件
    - split: 分割PDF文件
    - extract: 提取PDF内容
    """

    def __init__(
        self,
        agent_id: str = "pdf_tools",
        name: str = "PDF工具集",
        description: str = "统一的PDF处理工具，支持合并、分割和提取"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.DOCUMENT_PROCESSOR,
            version="2.0.0"
        )

    def build_graph(self) -> StateGraph:
        """构建PDF工具工作流"""
        workflow = StateGraph(dict)

        workflow.add_node("validate_input", self._validate_input)
        workflow.add_node("execute_operation", self._execute_operation)
        workflow.add_node("generate_report", self._generate_report)

        workflow.set_entry_point("validate_input")
        workflow.add_edge("validate_input", "execute_operation")
        workflow.add_edge("execute_operation", "generate_report")
        workflow.add_edge("generate_report", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "operation": "",
            "input_paths": [],
            "output_path": "",
            "options": {},
            "files_processed": 0,
            "total_files": 0,
            "results": [],
            "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": None,
            "status": "idle",
            "error": None
        }

    @workflow_node("validate_input")
    async def _validate_input(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """验证输入参数"""
        operation = state.get("operation", "")
        input_paths = state.get("input_paths", [])

        if not operation:
            state["error"] = "No operation specified"
            state["status"] = "error"
            return state

        if operation not in ["merge", "split", "extract"]:
            state["error"] = f"Invalid operation: {operation}"
            state["status"] = "error"
            return state

        if not input_paths:
            state["error"] = "No input files provided"
            state["status"] = "error"
            return state

        # 验证文件存在性和格式
        valid_files = []
        for file_path in input_paths:
            path = Path(file_path)
            if path.exists() and path.suffix.lower() == '.pdf':
                valid_files.append(str(path))
            else:
                print(f"Warning: File not found or not a PDF: {file_path}")

        if not valid_files:
            state["error"] = "No valid PDF files found"
            state["status"] = "error"
            return state

        state["input_paths"] = valid_files
        state["total_files"] = len(valid_files)
        state["status"] = "validated"

        return state

    @workflow_node("execute_operation")
    async def _execute_operation(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行指定操作"""
        operation = state.get("operation", "")
        input_paths = state.get("input_paths", [])
        output_path = state.get("output_path", "")
        options = state.get("options", {})

        try:
            if operation == "merge":
                result = await self._merge_pdfs(input_paths, output_path, options)
            elif operation == "split":
                result = await self._split_pdf(input_paths[0], output_path, options)
            elif operation == "extract":
                result = await self._extract_content(input_paths, options)
            else:
                raise ValueError(f"Unknown operation: {operation}")

            state["results"] = [result]
            state["files_processed"] = len(input_paths)
            state["status"] = "completed"

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"
            print(f"Error executing {operation}: {e}")

        return state

    async def _merge_pdfs(
        self,
        input_paths: List[str],
        output_path: str,
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """合并PDF文件"""
        try:
            from PyPDF2 import PdfMerger

            merger = PdfMerger()

            # 添加所有PDF文件
            for pdf_path in input_paths:
                merger.append(pdf_path)

            # 确定输出路径
            if not output_path:
                output_dir = Path(input_paths[0]).parent
                output_path = str(output_dir / "merged_output.pdf")

            # 确保输出目录存在
            output_dir = Path(output_path).parent
            output_dir.mkdir(parents=True, exist_ok=True)

            # 写入合并后的PDF
            merger.write(output_path)
            merger.close()

            # 获取文件信息
            file_size = os.path.getsize(output_path) / (1024 * 1024)

            return {
                "operation": "merge",
                "output_path": output_path,
                "source_files": input_paths,
                "total_pages": sum(self._get_pdf_page_count(p) for p in input_paths),
                "file_size_mb": round(file_size, 2),
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

        except ImportError:
            # PyPDF2 未安装
            return {
                "operation": "merge",
                "output_path": output_path or "merged.pdf",
                "source_files": input_paths,
                "total_pages": 0,
                "file_size_mb": 0.0,
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "note": "PyPDF2 not installed, simulation mode"
            }

    async def _split_pdf(
        self,
        input_path: str,
        output_path: str,
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """分割PDF文件"""
        try:
            from PyPDF2 import PdfReader, PdfWriter

            # 确定输出目录
            if not output_path:
                output_path = str(Path(input_path).parent / f"{Path(input_path).stem}_split")

            Path(output_path).mkdir(parents=True, exist_ok=True)

            reader = PdfReader(input_path)
            total_pages = len(reader.pages)

            split_mode = options.get("mode", "equal")
            chunks = []

            if split_mode == "equal":
                chunk_size = options.get("chunk_size", 10)
                for i in range(0, total_pages, chunk_size):
                    writer = PdfWriter()
                    end_page = min(i + chunk_size, total_pages)

                    for page_num in range(i, end_page):
                        writer.add_page(reader.pages[page_num])

                    chunk_path = os.path.join(output_path, f"chunk_{len(chunks)+1}.pdf")
                    with open(chunk_path, "wb") as f:
                        writer.write(f)

                    chunks.append({
                        "file": chunk_path,
                        "pages": list(range(i, end_page)),
                        "page_count": end_page - i
                    })

            elif split_mode == "range":
                ranges = options.get("ranges", [])
                for i, page_range in enumerate(ranges):
                    writer = PdfWriter()
                    start, end = page_range

                    for page_num in range(start, min(end + 1, total_pages)):
                        writer.add_page(reader.pages[page_num])

                    chunk_path = os.path.join(output_path, f"chunk_{i+1}.pdf")
                    with open(chunk_path, "wb") as f:
                        writer.write(f)

                    chunks.append({
                        "file": chunk_path,
                        "pages": list(range(start, min(end + 1, total_pages))),
                        "page_count": min(end + 1, total_pages) - start
                    })

            elif split_mode == "extract":
                pages = options.get("pages", [0])
                writer = PdfWriter()

                for page_num in pages:
                    if 0 <= page_num < total_pages:
                        writer.add_page(reader.pages[page_num])

                chunk_path = os.path.join(output_path, "extracted.pdf")
                with open(chunk_path, "wb") as f:
                    writer.write(f)

                chunks.append({
                    "file": chunk_path,
                    "pages": pages,
                    "page_count": len(pages)
                })

            return {
                "operation": "split",
                "output_dir": output_path,
                "source_file": input_path,
                "split_mode": split_mode,
                "chunks": chunks,
                "total_chunks": len(chunks),
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

        except ImportError:
            return {
                "operation": "split",
                "output_dir": output_path,
                "source_file": input_path,
                "split_mode": options.get("mode", "equal"),
                "chunks": [],
                "total_chunks": 0,
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "note": "PyPDF2 not installed, simulation mode"
            }

    async def _extract_content(
        self,
        input_paths: List[str],
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """提取PDF内容"""
        try:
            from PyPDF2 import PdfReader

            results = []
            extract_mode = options.get("mode", "all")

            for file_path in input_paths:
                reader = PdfReader(file_path)

                # 提取元数据
                metadata = {}
                if reader.metadata:
                    metadata = {
                        "title": reader.metadata.get("/Title", ""),
                        "author": reader.metadata.get("/Author", ""),
                        "subject": reader.metadata.get("/Subject", ""),
                        "creator": reader.metadata.get("/Creator", ""),
                        "producer": reader.metadata.get("/Producer", ""),
                        "creation_date": reader.metadata.get("/CreationDate", "")
                    }

                # 提取文本
                text_content = ""

                if extract_mode == "all":
                    for page in reader.pages:
                        text_content += page.extract_text() + "\n\n"
                elif extract_mode == "pages":
                    pages = options.get("pages", [])
                    for page_num in pages:
                        if 0 <= page_num < len(reader.pages):
                            text_content += f"--- Page {page_num + 1} ---\n"
                            text_content += reader.pages[page_num].extract_text() + "\n\n"

                results.append({
                    "file_path": file_path,
                    "text_content": text_content.strip(),
                    "metadata": metadata,
                    "page_count": len(reader.pages)
                })

            return {
                "operation": "extract",
                "results": results,
                "total_files": len(input_paths),
                "extract_mode": extract_mode,
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

        except ImportError:
            return {
                "operation": "extract",
                "results": [],
                "total_files": len(input_paths),
                "extract_mode": options.get("mode", "all"),
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "note": "PyPDF2 not installed, simulation mode"
            }

    def _get_pdf_page_count(self, pdf_path: str) -> int:
        """获取PDF页数"""
        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(pdf_path)
            return len(reader.pages)
        except:
            return 0

    @workflow_node("generate_report")
    async def _generate_report(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """生成操作报告"""
        results = state.get("results", [])
        operation = state.get("operation", "")

        print("\n" + "=" * 50)
        print(f"PDF {operation.capitalize()} Report")
        print("=" * 50)

        if results:
            result = results[0]

            if operation == "merge":
                print(f"Output: {result.get('output_path')}")
                print(f"Source files: {len(result.get('source_files', []))}")
                print(f"Total pages: {result.get('total_pages', 0)}")
                print(f"File size: {result.get('file_size_mb', 0)} MB")

            elif operation == "split":
                print(f"Source: {result.get('source_file')}")
                print(f"Mode: {result.get('split_mode')}")
                print(f"Output directory: {result.get('output_dir')}")
                print(f"Chunks created: {result.get('total_chunks', 0)}")

                for chunk in result.get("chunks", []):
                    print(f"  - {chunk['file']}: {chunk['page_count']} pages")

            elif operation == "extract":
                print(f"Files processed: {result.get('total_files', 0)}")
                print(f"Mode: {result.get('extract_mode')}")

                for file_result in result.get("results", []):
                    print(f"\nFile: {file_result['file_path']}")
                    print(f"Pages: {file_result['page_count']}")
                    print(f"Content length: {len(file_result['text_content'])} characters")

        print("=" * 50)

        state["status"] = "success"
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return state

    async def execute_operation(
        self,
        operation: str,
        input_paths: List[str],
        output_path: str = "",
        options: Dict = None
    ) -> Dict[str, Any]:
        """执行指定操作"""
        input_data = {
            "operation": operation,
            "input_paths": input_paths,
            "output_path": output_path,
            "options": options or {}
        }

        print("=" * 50)
        print(f"{self.name} - {operation.upper()}")
        print("=" * 50)
        print(f"Input files: {len(input_paths)}")
        print(f"Output: {output_path or 'auto'}")
        print("-" * 50)

        result = await self.execute(input_data)

        return result
