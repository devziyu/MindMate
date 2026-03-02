"""
文档转换器智能体

统一的文档转换工具，支持Word格式转换和Markdown互转。
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path

from langgraph.graph import StateGraph, END

from agents.core.base import BaseAgent, AgentType, workflow_node


class DocConverterAgent(BaseAgent):
    """
    文档转换器智能体

    支持的操作：
    - word_to_text: Word转文本
    - word_to_pdf: Word转PDF
    - to_markdown: 转换为Markdown
    - from_markdown: 从Markdown转换
    """

    def __init__(
        self,
        agent_id: str = "doc_converter",
        name: str = "文档转换器",
        description: str = "统一的文档转换工具，支持Word和Markdown格式"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.DOCUMENT_PROCESSOR,
            version="2.0.0"
        )

    def build_graph(self) -> StateGraph:
        """构建文档转换工作流"""
        workflow = StateGraph(dict)

        workflow.add_node("validate_input", self._validate_input)
        workflow.add_node("execute_conversion", self._execute_conversion)
        workflow.add_node("generate_report", self._generate_report)

        workflow.set_entry_point("validate_input")
        workflow.add_edge("validate_input", "execute_conversion")
        workflow.add_edge("execute_conversion", "generate_report")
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

        valid_operations = ["word_to_text", "word_to_pdf", "to_markdown", "from_markdown"]
        if operation not in valid_operations:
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
            if path.exists():
                valid_files.append(str(path))
            else:
                print(f"Warning: File not found: {file_path}")

        if not valid_files:
            state["error"] = "No valid files found"
            state["status"] = "error"
            return state

        state["input_paths"] = valid_files
        state["total_files"] = len(valid_files)
        state["status"] = "validated"

        return state

    @workflow_node("execute_conversion")
    async def _execute_conversion(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行指定转换"""
        operation = state.get("operation", "")
        input_paths = state.get("input_paths", [])
        output_path = state.get("output_path", "")
        options = state.get("options", {})

        try:
            results = []

            for file_path in input_paths:
                if operation == "word_to_text":
                    result = await self._word_to_text(file_path, output_path, options)
                elif operation == "word_to_pdf":
                    result = await self._word_to_pdf(file_path, output_path, options)
                elif operation == "to_markdown":
                    result = await self._to_markdown(file_path, output_path, options)
                elif operation == "from_markdown":
                    result = await self._from_markdown(file_path, output_path, options)
                else:
                    raise ValueError(f"Unknown operation: {operation}")

                results.append(result)

            state["results"] = results
            state["files_processed"] = len(input_paths)
            state["status"] = "completed"

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"
            print(f"Error executing {operation}: {e}")

        return state

    async def _word_to_text(
        self,
        input_path: str,
        output_path: str,
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Word转文本"""
        try:
            from docx import Document

            doc = Document(input_path)
            text_content = "\n".join([para.text for para in doc.paragraphs])
            word_count = len(text_content.split())

            # 确定输出路径
            if not output_path:
                txt_output = str(Path(input_path).with_suffix('.txt'))
            else:
                txt_output = output_path

            # 保存文本文件
            with open(txt_output, "w", encoding="utf-8") as f:
                f.write(text_content)

            return {
                "operation": "word_to_text",
                "input_path": input_path,
                "output_path": txt_output,
                "word_count": word_count,
                "paragraph_count": len(doc.paragraphs),
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

        except ImportError:
            return {
                "operation": "word_to_text",
                "input_path": input_path,
                "output_path": output_path or str(Path(input_path).with_suffix('.txt')),
                "word_count": 0,
                "paragraph_count": 0,
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "note": "python-docx not installed"
            }

    async def _word_to_pdf(
        self,
        input_path: str,
        output_path: str,
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Word转PDF"""
        # 确定输出路径
        if not output_path:
            pdf_output = str(Path(input_path).with_suffix('.pdf'))
        else:
            pdf_output = output_path

        # 注意：这需要额外的库如docx2pdf或win32com
        # 这里提供一个基础框架
        return {
            "operation": "word_to_pdf",
            "input_path": input_path,
            "output_path": pdf_output,
            "success": False,
            "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "note": "Word to PDF requires additional libraries (docx2pdf)"
        }

    async def _to_markdown(
        self,
        input_path: str,
        output_path: str,
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """转换为Markdown"""
        path = Path(input_path)
        file_ext = path.suffix.lower()

        # 确定输出路径
        if not output_path:
            output_path = str(path.with_suffix('.md'))

        if file_ext in ['.docx', '.doc']:
            return await self._word_to_markdown(input_path, output_path)
        elif file_ext in ['.html', '.htm']:
            return await self._html_to_markdown(input_path, output_path)
        elif file_ext in ['.txt']:
            return await self._text_to_markdown(input_path, output_path)
        elif file_ext == '.md':
            # 已经是Markdown，直接复制
            return await self._copy_markdown(input_path, output_path)
        else:
            return {
                "operation": "to_markdown",
                "input_path": input_path,
                "output_path": output_path,
                "content_length": 0,
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "note": f"Unsupported format: {file_ext}"
            }

    async def _word_to_markdown(self, input_path: str, output_path: str) -> Dict[str, Any]:
        """Word转Markdown"""
        try:
            from docx import Document

            doc = Document(input_path)
            markdown_lines = []

            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    # 简单的转换逻辑
                    if para.style.name.startswith("Heading"):
                        level = int(para.style.name[-1]) if para.style.name[-1].isdigit() else 1
                        markdown_lines.append("#" * level + " " + text)
                    else:
                        markdown_lines.append(text)
                    markdown_lines.append("")

            markdown_content = "\n".join(markdown_lines)

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(markdown_content)

            return {
                "operation": "to_markdown",
                "input_path": input_path,
                "output_path": output_path,
                "source_format": "word",
                "content_length": len(markdown_content),
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

        except ImportError:
            return {
                "operation": "to_markdown",
                "input_path": input_path,
                "output_path": output_path,
                "source_format": "word",
                "content_length": 0,
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "note": "python-docx not installed"
            }

    async def _html_to_markdown(self, input_path: str, output_path: str) -> Dict[str, Any]:
        """HTML转Markdown"""
        try:
            # 尝试使用 markdownify 或 html2text
            try:
                from markdownify import markdownify as md

                with open(input_path, "r", encoding="utf-8") as f:
                    html_content = f.read()

                markdown_content = md(html_content)

            except ImportError:
                # 尝试 html2text
                import html2text

                with open(input_path, "r", encoding="utf-8") as f:
                    html_content = f.read()

                h = html2text.HTML2Text()
                h.ignore_links = False
                markdown_content = h.handle(html_content)

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(markdown_content)

            return {
                "operation": "to_markdown",
                "input_path": input_path,
                "output_path": output_path,
                "source_format": "html",
                "content_length": len(markdown_content),
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

        except Exception:
            return {
                "operation": "to_markdown",
                "input_path": input_path,
                "output_path": output_path,
                "source_format": "html",
                "content_length": 0,
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "note": "HTML conversion libraries not installed"
            }

    async def _text_to_markdown(self, input_path: str, output_path: str) -> Dict[str, Any]:
        """文本转Markdown"""
        with open(input_path, "r", encoding="utf-8") as f:
            text_content = f.read()

        # 简单的文本转Markdown（添加标题）
        path = Path(input_path)
        markdown_content = f"# {path.stem}\n\n{text_content}"

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(markdown_content)

        return {
            "operation": "to_markdown",
            "input_path": input_path,
            "output_path": output_path,
            "source_format": "text",
            "content_length": len(markdown_content),
            "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

    async def _copy_markdown(self, input_path: str, output_path: str) -> Dict[str, Any]:
        """复制Markdown文件"""
        with open(input_path, "r", encoding="utf-8") as f:
            content = f.read()

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

        return {
            "operation": "to_markdown",
            "input_path": input_path,
            "output_path": output_path,
            "source_format": "markdown",
            "content_length": len(content),
            "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

    async def _from_markdown(
        self,
        input_path: str,
        output_path: str,
        options: Dict[str, Any]
    ) -> Dict[str, Any]:
        """从Markdown转换"""
        target_format = options.get("target_format", "html")

        with open(input_path, "r", encoding="utf-8") as f:
            markdown_content = f.read()

        # 确定输出路径
        if not output_path:
            if target_format == "html":
                output_path = str(Path(input_path).with_suffix('.html'))
            elif target_format == "pdf":
                output_path = str(Path(input_path).with_suffix('.pdf'))
            else:
                output_path = str(Path(input_path).with_suffix('.txt'))

        if target_format == "html":
            return await self._markdown_to_html(markdown_content, input_path, output_path)
        elif target_format == "pdf":
            return await self._markdown_to_pdf(markdown_content, input_path, output_path)
        else:
            return {
                "operation": "from_markdown",
                "input_path": input_path,
                "output_path": output_path,
                "target_format": target_format,
                "success": False,
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "note": f"Unsupported target format: {target_format}"
            }

    async def _markdown_to_html(
        self,
        markdown_content: str,
        input_path: str,
        output_path: str
    ) -> Dict[str, Any]:
        """Markdown转HTML"""
        try:
            import markdown

            html_content = markdown.markdown(markdown_content)

            # 添加基础HTML结构
            full_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{Path(input_path).stem}</title>
</head>
<body>
{html_content}
</body>
</html>"""

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(full_html)

            return {
                "operation": "from_markdown",
                "input_path": input_path,
                "output_path": output_path,
                "target_format": "html",
                "success": True,
                "content_length": len(html_content),
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

        except ImportError:
            return {
                "operation": "from_markdown",
                "input_path": input_path,
                "output_path": output_path,
                "target_format": "html",
                "success": False,
                "content_length": 0,
                "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "note": "markdown library not installed"
            }

    async def _markdown_to_pdf(
        self,
        markdown_content: str,
        input_path: str,
        output_path: str
    ) -> Dict[str, Any]:
        """Markdown转PDF"""
        # 注意：这需要额外的库如weasyprint或pdfkit
        return {
            "operation": "from_markdown",
            "input_path": input_path,
            "output_path": output_path,
            "target_format": "pdf",
            "success": False,
            "process_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "note": "Markdown to PDF requires additional libraries (weasyprint/pdfkit)"
        }

    @workflow_node("generate_report")
    async def _generate_report(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """生成转换报告"""
        results = state.get("results", [])
        operation = state.get("operation", "")

        print("\n" + "=" * 50)
        print(f"Document Conversion Report - {operation}")
        print("=" * 50)

        for result in results:
            print(f"\nInput: {result['input_path']}")
            print(f"Output: {result['output_path']}")
            print(f"Operation: {result['operation']}")

            if 'word_count' in result:
                print(f"Word count: {result['word_count']}")

            if 'paragraph_count' in result:
                print(f"Paragraphs: {result['paragraph_count']}")

            if 'content_length' in result:
                print(f"Content length: {result['content_length']} characters")

            if 'note' in result:
                print(f"Note: {result['note']}")

        print("\n" + "=" * 50)

        state["status"] = "success"
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return state

    async def convert(
        self,
        operation: str,
        input_paths: List[str],
        output_path: str = "",
        options: Dict = None
    ) -> Dict[str, Any]:
        """执行指定转换"""
        input_data = {
            "operation": operation,
            "input_paths": input_paths,
            "output_path": output_path,
            "options": options or {}
        }

        print("=" * 50)
        print(f"{self.name} - {operation}")
        print("=" * 50)
        print(f"Input files: {len(input_paths)}")
        print(f"Output: {output_path or 'auto'}")
        print("-" * 50)

        result = await self.execute(input_data)

        return result
