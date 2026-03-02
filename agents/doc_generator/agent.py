"""
文档生成器智能体（增强版）

提供多种文档生成功能：
- API文档生成：从代码提取函数、类定义并生成API文档
- 代码注释生成：为缺少注释的函数和类生成注释
- README生成：自动生成项目README文档
- 架构文档生成：分析项目结构并生成架构文档
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path
import re
import ast
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType


class DocGeneratorAgent(BaseAgent):
    """
    文档生成器智能体

    支持以下操作（通过operation参数选择）：
    - api: 生成API文档
    - comments: 生成代码注释
    - readme: 生成README文档
    - architecture: 生成架构文档
    - all: 生成所有文档（默认）
    """

    def __init__(
        self,
        agent_id: str = "doc_generator",
        name: str = "文档生成器",
        description: str = "自动生成API文档、代码注释、README和架构文档"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建文档生成工作流"""
        workflow = StateGraph(dict)

        workflow.add_node("scan_project", self._scan_project_node)
        workflow.add_node("extract_info", self._extract_info_node)
        workflow.add_node("generate_docs", self._generate_docs_node)
        workflow.add_node("write_files", self._write_files_node)

        workflow.set_entry_point("scan_project")
        workflow.add_edge("scan_project", "extract_info")
        workflow.add_edge("extract_info", "generate_docs")
        workflow.add_edge("generate_docs", "write_files")
        workflow.add_edge("write_files", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "target_path": "",
            "operation": "all",
            "output_path": "",
            "options": {},
            "project_info": {},
            "extracted_data": {
                "api_docs": [],
                "module_structure": [],
                "classes": [],
                "functions": []
            },
            "generated_docs": {},
            "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": None,
            "status": "idle",
            "error": None
        }

    async def _scan_project_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """扫描项目结构"""
        target_path = Path(state.get("target_path", ""))

        if not target_path.exists():
            state["error"] = f"Path not found: {target_path}"
            state["status"] = "error"
            return state

        # 收集项目信息
        project_info = self._collect_project_info(target_path)
        state["project_info"] = project_info

        # 扫描代码文件
        code_extensions = {'.py', '.js', '.ts', '.java', '.go', '.rs'}
        code_files = []

        if target_path.is_file():
            if target_path.suffix in code_extensions:
                code_files.append(target_path)
        else:
            code_files = [
                f for f in target_path.rglob('*')
                if f.suffix in code_extensions and 'venv' not in str(f) and '__pycache__' not in str(f)
            ]

        state["files_to_process"] = [str(f) for f in code_files]
        state["total_files"] = len(code_files)

        # 设置输出路径
        output_dir = target_path.parent if target_path.is_file() else target_path
        state["output_path"] = str(output_dir)

        print(f"Found {len(code_files)} code files")
        print(f"Project: {project_info.get('name', 'Unknown')}")

        state["status"] = "scanned"
        return state

    async def _extract_info_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """提取代码信息"""
        files_to_process = state.get("files_to_process", [])
        extracted_data = state.get("extracted_data", {
            "api_docs": [],
            "module_structure": [],
            "classes": [],
            "functions": []
        })

        for file_path in files_to_process:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                # 提取API文档信息
                api_doc = self._extract_api_docs(content, file_path)
                extracted_data["api_docs"].append(api_doc)

                # 提取模块结构
                module_info = self._extract_module_structure(content, file_path)
                extracted_data["module_structure"].append(module_info)

                # 收集所有类和函数
                if api_doc.get("classes"):
                    extracted_data["classes"].extend([
                        {**cls, "file_path": file_path}
                        for cls in api_doc["classes"]
                    ])

                if api_doc.get("functions"):
                    extracted_data["functions"].extend([
                        {**func, "file_path": file_path}
                        for func in api_doc["functions"]
                    ])

                print(f"  Extracted from {Path(file_path).name}: "
                      f"{len(api_doc['functions'])} functions, {len(api_doc['classes'])} classes")

            except Exception as e:
                print(f"  Failed to extract from {file_path}: {e}")

        state["extracted_data"] = extracted_data
        state["status"] = "extracted"
        return state

    async def _generate_docs_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """生成文档"""
        operation = state.get("operation", "all")
        project_info = state.get("project_info", {})
        extracted_data = state.get("extracted_data", {})
        output_path = state.get("output_path", "")

        generated_docs = {}

        # 确定要生成的文档
        docs_to_generate = []
        if operation == "all":
            docs_to_generate = ["api", "readme", "architecture"]
        elif operation in ["api", "comments", "readme", "architecture"]:
            docs_to_generate = [operation]

        # 生成文档
        for doc_type in docs_to_generate:
            print(f"\nGenerating {doc_type} documentation...")
            print("-" * 50)

            if doc_type == "api":
                generated_docs["api"] = self._generate_api_docs(extracted_data, project_info)
            elif doc_type == "readme":
                generated_docs["readme"] = self._generate_readme(project_info, extracted_data)
            elif doc_type == "architecture":
                generated_docs["architecture"] = self._generate_architecture_doc(
                    project_info, extracted_data["module_structure"]
                )
            elif doc_type == "comments":
                generated_docs["comments"] = self._generate_comments(extracted_data)

        state["generated_docs"] = generated_docs
        state["status"] = "generated"
        return state

    async def _write_files_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """写入文档文件"""
        generated_docs = state.get("generated_docs", {})
        output_path = state.get("output_path", "")
        options = state.get("options", {})
        write_files = options.get("write", True)

        if not write_files:
            print("\nDry run - skipping file writes")
            state["status"] = "success"
            return state

        files_written = []

        # 写入API文档
        if "api" in generated_docs:
            api_path = Path(output_path) / "API_DOCUMENTATION.md"
            with open(api_path, 'w', encoding='utf-8') as f:
                f.write(generated_docs["api"])
            files_written.append(str(api_path))
            print(f"Written: API_DOCUMENTATION.md")

        # 写入README
        if "readme" in generated_docs:
            readme_path = Path(output_path) / "README.md"
            with open(readme_path, 'w', encoding='utf-8') as f:
                f.write(generated_docs["readme"])
            files_written.append(str(readme_path))
            print(f"Written: README.md")

        # 写入架构文档
        if "architecture" in generated_docs:
            arch_path = Path(output_path) / "ARCHITECTURE.md"
            with open(arch_path, 'w', encoding='utf-8') as f:
                f.write(generated_docs["architecture"])
            files_written.append(str(arch_path))
            print(f"Written: ARCHITECTURE.md")

        # 写入注释（如果有）
        if "comments" in generated_docs:
            comments_path = Path(output_path) / "GENERATED_COMMENTS.md"
            with open(comments_path, 'w', encoding='utf-8') as f:
                f.write(generated_docs["comments"])
            files_written.append(str(comments_path))
            print(f"Written: GENERATED_COMMENTS.md")

        state["files_written"] = files_written
        state["status"] = "success"
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        print(f"\n{'='*50}")
        print(f"Documentation Generation Complete")
        print(f"{'='*50}")
        print(f"Files generated: {len(files_written)}")

        return state

    # ============== 项目信息收集 ==============

    def _collect_project_info(self, project_path: Path) -> Dict[str, Any]:
        """收集项目信息"""
        info = {
            "name": project_path.name,
            "path": str(project_path),
            "description": "",
            "version": "1.0.0",
            "author": "",
            "license": "MIT",
            "dependencies": [],
            "scripts": {}
        }

        # 读取配置文件
        config_files = [
            ("pyproject.toml", self._parse_pyproject),
            ("setup.py", self._parse_setup_py),
            ("package.json", self._parse_package_json),
            ("README.md", self._parse_readme)
        ]

        for filename, parser in config_files:
            config_file = project_path / filename
            if config_file.exists():
                try:
                    with open(config_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    parsed_info = parser(content)
                    info.update(parsed_info)
                    break
                except Exception as e:
                    print(f"  Failed to parse {filename}: {e}")

        return info

    def _parse_pyproject(self, content: str) -> Dict[str, Any]:
        """解析pyproject.toml"""
        info = {}
        try:
            import tomli
            data = tomli.loads(content)
            if "project" in data:
                project = data["project"]
                info["name"] = project.get("name", info["name"])
                info["description"] = project.get("description", "")
                info["version"] = project.get("version", "1.0.0")
                info["dependencies"] = project.get("dependencies", [])
        except ImportError:
            # 简单解析
            for line in content.split('\n'):
                if 'name = ' in line:
                    info["name"] = line.split('=')[1].strip().strip('"\'')
                elif 'description = ' in line:
                    info["description"] = line.split('=')[1].strip().strip('"\'')
        except Exception:
            pass
        return info

    def _parse_setup_py(self, content: str) -> Dict[str, Any]:
        """解析setup.py"""
        info = {}
        name_match = re.search(r'name\s*=\s*["\']([^"\']+)["\']', content)
        if name_match:
            info["name"] = name_match.group(1)
        return info

    def _parse_package_json(self, content: str) -> Dict[str, Any]:
        """解析package.json"""
        info = {}
        try:
            import json
            data = json.loads(content)
            info["name"] = data.get("name", info["name"])
            info["description"] = data.get("description", "")
            info["version"] = data.get("version", "1.0.0")
            info["dependencies"] = list(data.get("dependencies", {}).keys())
            info["scripts"] = data.get("scripts", {})
        except Exception:
            pass
        return info

    def _parse_readme(self, content: str) -> Dict[str, Any]:
        """解析README"""
        info = {}
        # 提取标题
        first_line = content.split('\n')[0]
        if first_line.startswith('#'):
            info["name"] = first_line.lstrip('#').strip()
        return info

    # ============== API文档生成 ==============

    def _extract_api_docs(self, content: str, file_path: str) -> Dict[str, Any]:
        """提取API文档信息"""
        language = self._detect_language(file_path)

        if language == "python":
            return self._extract_python_docs(content, file_path)
        else:
            return self._extract_generic_docs(content, file_path, language)

    def _extract_python_docs(self, content: str, file_path: str) -> Dict[str, Any]:
        """提取Python文档"""
        try:
            tree = ast.parse(content)

            functions = []
            classes = []

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    func_info = {
                        "name": node.name,
                        "lineno": node.lineno,
                        "args": [arg.arg for arg in node.args.args],
                        "returns": ast.unparse(node.returns) if hasattr(ast, 'unparse') and node.returns else None,
                        "docstring": ast.get_docstring(node),
                        "decorators": [ast.unparse(d) for d in node.decorator_list] if hasattr(ast, 'unparse') else [],
                        "is_async": isinstance(node, ast.AsyncFunctionDef)
                    }
                    functions.append(func_info)

                elif isinstance(node, ast.ClassDef):
                    methods = []
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef):
                            method_info = {
                                "name": item.name,
                                "lineno": item.lineno,
                                "args": [arg.arg for arg in item.args.args],
                                "docstring": ast.get_docstring(item),
                                "is_async": isinstance(item, ast.AsyncFunctionDef)
                            }
                            methods.append(method_info)

                    class_info = {
                        "name": node.name,
                        "lineno": node.lineno,
                        "bases": [ast.unparse(base) for base in node.bases] if hasattr(ast, 'unparse') else [],
                        "docstring": ast.get_docstring(node),
                        "methods": methods
                    }
                    classes.append(class_info)

            module_name = Path(file_path).stem

            return {
                "file_path": file_path,
                "module_name": module_name,
                "functions": functions,
                "classes": classes,
                "docstring_coverage": 0.0
            }

        except Exception as e:
            print(f"  Failed to parse Python: {e}")
            return self._extract_generic_docs(content, file_path, "python")

    def _extract_generic_docs(self, content: str, file_path: str, language: str) -> Dict[str, Any]:
        """提取通用文档"""
        functions = []
        classes = []
        lines = content.split('\n')

        for i, line in enumerate(lines, 1):
            # 检测类
            if re.match(r'class\s+\w+', line):
                class_name = re.search(r'class\s+(\w+)', line).group(1)
                classes.append({
                    "name": class_name,
                    "lineno": i,
                    "docstring": None,
                    "methods": []
                })

        module_name = Path(file_path).stem

        return {
            "file_path": file_path,
            "module_name": module_name,
            "functions": functions,
            "classes": classes,
            "docstring_coverage": 0.0
        }

    def _generate_api_docs(self, extracted_data: Dict[str, Any], project_info: Dict[str, Any]) -> str:
        """生成API文档"""
        lines = []

        # 标题
        lines.append(f"# {project_info.get('name', 'API')} API Documentation")
        lines.append("")
        lines.append(f"**Version:** {project_info.get('version', '1.0.0')}")
        lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")
        if project_info.get("description"):
            lines.append(f"{project_info['description']}")
            lines.append("")
        lines.append("---")
        lines.append("")

        # 目录
        api_docs = extracted_data.get("api_docs", [])
        if api_docs:
            lines.append("## Table of Contents")
            lines.append("")
            for doc in api_docs:
                module_name = doc.get("module_name", Path(doc["file_path"]).stem)
                lines.append(f"- [{module_name}](#{module_name.lower().replace('_', '-')})")
            lines.append("")

        # 每个模块的文档
        for doc in api_docs:
            module_name = doc.get("module_name", Path(doc["file_path"]).stem)
            file_path = doc["file_path"]

            lines.append(f"## {module_name}")
            lines.append("")
            lines.append(f"**File:** `{file_path}`")
            lines.append("")

            # 函数
            if doc.get("functions"):
                lines.append("### Functions")
                lines.append("")
                for func in doc["functions"]:
                    lines.append(f"#### `{func['name']}()`")
                    lines.append("")
                    lines.append(f"**Line:** {func['lineno']}")

                    if func.get("args"):
                        args_str = ", ".join(func['args'])
                        lines.append(f"**Parameters:** `{args_str}`")

                    if func.get("returns"):
                        lines.append(f"**Returns:** `{func['returns']}`")

                    if func.get("is_async"):
                        lines.append(f"**Async:** Yes")

                    if func.get("docstring"):
                        lines.append(f"**Description:**")
                        lines.append("```")
                        lines.append(func['docstring'])
                        lines.append("```")

                    if not func.get("docstring"):
                        lines.append(f"*⚠️ Missing documentation*")

                    lines.append("")

            # 类
            if doc.get("classes"):
                lines.append("### Classes")
                lines.append("")
                for cls in doc["classes"]:
                    lines.append(f"#### `{cls['name']}`")
                    lines.append("")
                    lines.append(f"**Line:** {cls['lineno']}")

                    if cls.get("bases"):
                        bases = ", ".join(cls['bases'])
                        lines.append(f"**Inherits from:** `{bases}`")

                    if cls.get("docstring"):
                        lines.append(f"**Description:**")
                        lines.append("```")
                        lines.append(cls['docstring'])
                        lines.append("```")
                    else:
                        lines.append("*⚠️ Missing documentation*")

                    if cls.get("methods"):
                        lines.append("**Methods:**")
                        lines.append("")
                        for method in cls["methods"]:
                            async_prefix = "async " if method.get("is_async") else ""
                            args_str = ", ".join(method['args']) if method.get('args') else ""
                            lines.append(f"- `{async_prefix}{method['name']}({args_str})` (Line {method['lineno']})")
                            if method.get("docstring"):
                                lines.append(f"  - {method['docstring'][:80]}...")
                            else:
                                lines.append(f"  - *⚠️ Missing documentation*")

                    lines.append("")

            lines.append("---")
            lines.append("")

        return "\n".join(lines)

    # ============== README生成 ==============

    def _generate_readme(self, project_info: Dict[str, Any], extracted_data: Dict[str, Any]) -> str:
        """生成README文档"""
        lines = []

        # 标题和徽章
        lines.append(f"# {project_info.get('name', 'Project')}")
        lines.append("")

        # 描述
        if project_info.get("description"):
            lines.append(project_info["description"])
            lines.append("")

        # 项目状态
        lines.append("## 📋 Overview")
        lines.append("")
        lines.append(f"**Version:** {project_info.get('version', '1.0.0')}")
        lines.append(f"**License:** {project_info.get('license', 'MIT')}")
        lines.append("")

        # 特性
        lines.append("## ✨ Features")
        lines.append("")
        lines.append("- Feature 1")
        lines.append("- Feature 2")
        lines.append("- Feature 3")
        lines.append("")

        # 安装
        lines.append("## 🚀 Installation")
        lines.append("")
        lines.append("```bash")
        lines.append("# Installation instructions")
        lines.append("```")
        lines.append("")

        # 使用方法
        lines.append("## 💻 Usage")
        lines.append("")
        lines.append("```python")
        lines.append("# Usage examples")
        lines.append("```")
        lines.append("")

        # 依赖
        deps = project_info.get("dependencies", [])
        if deps:
            lines.append("## 📦 Dependencies")
            lines.append("")
            for dep in deps[:10]:
                lines.append(f"- {dep}")
            lines.append("")

        # 项目结构
        module_structure = extracted_data.get("module_structure", [])
        if module_structure:
            lines.append("## 📁 Project Structure")
            lines.append("")
            lines.append("```")
            for module in module_structure[:20]:
                lines.append(module.get("path", ""))
            lines.append("```")
            lines.append("")

        # API文档链接
        lines.append("## 📚 Documentation")
        lines.append("")
        lines.append("- [API Documentation](./API_DOCUMENTATION.md)")
        lines.append("- [Architecture](./ARCHITECTURE.md)")
        lines.append("")

        # 贡献
        lines.append("## 🤝 Contributing")
        lines.append("")
        lines.append("Contributions are welcome! Please feel free to submit a Pull Request.")
        lines.append("")

        # 许可证
        lines.append("## 📄 License")
        lines.append("")
        lines.append(f"This project is licensed under the {project_info.get('license', 'MIT')} License.")
        lines.append("")

        return "\n".join(lines)

    # ============== 架构文档生成 ==============

    def _extract_module_structure(self, content: str, file_path: str) -> Dict[str, Any]:
        """提取模块结构"""
        rel_path = Path(file_path)

        return {
            "path": str(rel_path),
            "name": rel_path.stem,
            "type": "module" if rel_path.suffix == ".py" else "file"
        }

    def _generate_architecture_doc(
        self, project_info: Dict[str, Any], module_structure: List[Dict[str, Any]]
    ) -> str:
        """生成架构文档"""
        lines = []

        lines.append(f"# {project_info.get('name', 'Project')} Architecture")
        lines.append("")
        lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")
        lines.append("---")
        lines.append("")

        # 概述
        lines.append("## 🏗️ Overview")
        lines.append("")
        lines.append("This document describes the architecture and design of the project.")
        lines.append("")

        # 项目结构
        lines.append("## 📂 Project Structure")
        lines.append("")
        lines.append("```")
        for module in sorted(module_structure, key=lambda x: x["path"]):
            lines.append(module["path"])
        lines.append("```")
        lines.append("")

        # 统计信息
        lines.append("## 📊 Statistics")
        lines.append("")
        lines.append(f"- Total Files: {len(module_structure)}")
        lines.append(f"- Modules: {len([m for m in module_structure if m['type'] == 'module'])}")
        lines.append("")

        # 设计原则
        lines.append("## 🎯 Design Principles")
        lines.append("")
        lines.append("- **Modularity**: Code is organized into logical modules")
        lines.append("- **SOLID**: Following SOLID principles")
        lines.append("- **DRY**: Don't Repeat Yourself")
        lines.append("- **Separation of Concerns**: Clear separation between components")
        lines.append("")

        # 技术栈
        lines.append("## 🛠️ Technology Stack")
        lines.append("")
        lines.append("- **Language**: Python")
        deps = project_info.get("dependencies", [])
        if deps:
            lines.append("- **Key Dependencies:**")
            for dep in deps[:5]:
                lines.append(f"  - {dep}")
        lines.append("")

        # 数据流
        lines.append("## 🔄 Data Flow")
        lines.append("")
        lines.append("```mermaid")
        lines.append("graph LR")
        lines.append("    A[Input] --> B[Processing]")
        lines.append("    B --> C[Output]")
        lines.append("```")
        lines.append("")

        return "\n".join(lines)

    # ============== 注释生成 ==============

    def _generate_comments(self, extracted_data: Dict[str, Any]) -> str:
        """生成代码注释建议"""
        lines = []

        lines.append("# Generated Code Comments")
        lines.append("")
        lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")
        lines.append("This document contains suggested documentation for functions and classes.")
        lines.append("")
        lines.append("---")
        lines.append("")

        functions = extracted_data.get("functions", [])
        classes = extracted_data.get("classes", [])

        # 函数注释
        if functions:
            lines.append("## Functions")
            lines.append("")

            for func in functions:
                if not func.get("docstring"):
                    lines.append(f"### `{func['name']}()`")
                    lines.append("")
                    lines.append(f"**File:** {func['file_path']}")
                    lines.append(f"**Line:** {func['lineno']}")
                    lines.append("")

                    args_str = ", ".join(func.get('args', []))
                    if args_str:
                        lines.append("**Parameters:**")
                        lines.append("")
                        for arg in func.get('args', []):
                            lines.append(f"- `{arg}`: (TODO: add description)")
                        lines.append("")

                    lines.append("**Returns:**")
                    lines.append("")
                    lines.append("(TODO: add return description)")
                    lines.append("")

                    lines.append("**Example:**")
                    lines.append("```python")
                    lines.append(f"# {func['name']}({args_str})")
                    lines.append("```")
                    lines.append("")

                    lines.append("**Suggested Docstring:**")
                    lines.append("```python")
                    lines.append(f'"""')
                    lines.append(f'Brief description of {func["name"]}.')
                    lines.append("")
                    if args_str:
                        lines.append("Args:")
                        for arg in func.get('args', []):
                            lines.append(f"    {arg}: Description of {arg}")
                        lines.append("")
                    lines.append("Returns:")
                    lines.append("    Description of return value")
                    lines.append(f'"""')
                    lines.append("```")
                    lines.append("")
                    lines.append("---")
                    lines.append("")

        # 类注释
        if classes:
            lines.append("## Classes")
            lines.append("")

            for cls in classes:
                if not cls.get("docstring"):
                    lines.append(f"### `{cls['name']}`")
                    lines.append("")
                    lines.append(f"**File:** {cls['file_path']}")
                    lines.append(f"**Line:** {cls['lineno']}")
                    lines.append("")

                    if cls.get("bases"):
                        lines.append(f"**Inherits:** `{', '.join(cls['bases'])}`")
                        lines.append("")

                    lines.append("**Suggested Docstring:**")
                    lines.append("```python")
                    lines.append(f'"""')
                    lines.append(f'Brief description of {cls["name"]} class.')
                    lines.append("")
                    lines.append('Attributes:')
                    lines.append('    (TODO: add attributes)')
                    lines.append("")
                    lines.append('Example:')
                    lines.append('    ```python')
                    lines.append(f'    # {cls["name"]} usage example')
                    lines.append('    ```')
                    lines.append(f'"""')
                    lines.append("```")
                    lines.append("")
                    lines.append("---")
                    lines.append("")

        return "\n".join(lines)

    # ============== 工具方法 ==============

    def _detect_language(self, file_path: str) -> str:
        """检测文件语言"""
        ext = Path(file_path).suffix.lower()
        mapping = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.java': 'java',
            '.go': 'go',
            '.rs': 'rust'
        }
        return mapping.get(ext, 'unknown')

    # ============== 公共接口 ==============

    async def execute(
        self,
        input_data: Dict[str, Any],
        config: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        执行文档生成操作

        Args:
            input_data: 包含以下键的字典
                - target_path: 目标路径（必需）
                - operation: 操作类型 (api|comments|readme|architecture|all)
                - options: 可选参数
                    - write: 是否写入文件（默认True）

        Returns:
            执行结果字典
        """
        return await super().execute(input_data, config)

    async def generate_api(self, target_path: str, write: bool = True) -> Dict[str, Any]:
        """生成API文档"""
        return await self.execute({
            "target_path": target_path,
            "operation": "api",
            "options": {"write": write}
        })

    async def generate_readme(self, target_path: str, write: bool = True) -> Dict[str, Any]:
        """生成README"""
        return await self.execute({
            "target_path": target_path,
            "operation": "readme",
            "options": {"write": write}
        })

    async def generate_architecture(self, target_path: str, write: bool = True) -> Dict[str, Any]:
        """生成架构文档"""
        return await self.execute({
            "target_path": target_path,
            "operation": "architecture",
            "options": {"write": write}
        })

    async def generate_comments(self, target_path: str, write: bool = True) -> Dict[str, Any]:
        """生成代码注释建议"""
        return await self.execute({
            "target_path": target_path,
            "operation": "comments",
            "options": {"write": write}
        })

    async def generate_all(self, target_path: str, write: bool = True) -> Dict[str, Any]:
        """生成所有文档"""
        return await self.execute({
            "target_path": target_path,
            "operation": "all",
            "options": {"write": write}
        })
