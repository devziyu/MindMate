"""
测试生成智能体

自动为代码生成测试用例，类似 Claude Code 的测试生成功能。
"""
# 防止 pytest 将此模块中的类识别为测试类
__test__ = False

from typing import Dict, Any, List, Optional, TypedDict
from datetime import datetime
from pathlib import Path
from langgraph.graph import StateGraph, END
import ast
import inspect

from agents.core import BaseAgent, AgentType


class TestCase(TypedDict):
    """测试用例"""
    name: str
    description: str
    test_code: str
    setup_code: Optional[str]
    teardown_code: Optional[str]
    assertions: List[str]


class TestSuite(TypedDict):
    """测试套件"""
    file_path: str
    test_cases: List[TestCase]
    imports_needed: List[str]
    fixtures_needed: List[str]


class CodeAnalysisState(TypedDict):
    """代码分析状态"""
    target_path: str
    options: Dict[str, Any]
    files_processed: int
    total_files: int
    results: List[Dict[str, Any]]
    start_time: str
    end_time: Optional[str]
    status: str
    error: Optional[str]


class TestGeneratorAgent(BaseAgent):
    """
    测试生成智能体

    功能：
    - 分析代码结构
    - 生成单元测试
    - 生成测试数据
    - 支持 pytest/unittest 格式
    """

    def __init__(
        self,
        agent_id: str = "test_generator",
        name: str = "测试生成智能体",
        description: str = "自动生成单元测试用例"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建测试生成工作流"""
        workflow = StateGraph(CodeAnalysisState)

        workflow.add_node("parse_code", self._parse_code_node)
        workflow.add_node("generate_tests", self._generate_tests_node)
        workflow.add_node("write_test_file", self._write_test_file_node)

        workflow.set_entry_point("parse_code")
        workflow.add_edge("parse_code", "generate_tests")
        workflow.add_edge("generate_tests", "write_test_file")
        workflow.add_edge("write_test_file", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "target_path": "",
            "options": {},
            "files_processed": 0,
            "total_files": 0,
            "results": [],
            "test_file_path": None,
            "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": None,
            "status": "idle",
            "error": None
        }

    async def _parse_code_node(self, state: CodeAnalysisState) -> CodeAnalysisState:
        """解析目标代码文件"""
        target_path = Path(state.get("target_path", ""))

        if not target_path.exists():
            state["error"] = f"File not found: {target_path}"
            state["status"] = "error"
            return state

        try:
            with open(target_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 解析 AST
            tree = ast.parse(content)

            # 提取函数和类
            functions = []
            classes = []

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    decorators = [ast.unparse(d) for d in node.decorator_list]
                    functions.append({
                        "name": node.name,
                        "args": [arg.arg for arg in node.args.args],
                        "returns": ast.unparse(node.returns) if node.returns else None,
                        "decorators": decorators,
                        "is_async": isinstance(node, ast.AsyncFunctionDef),
                        "docstring": ast.get_docstring(node)
                    })
                elif isinstance(node, ast.ClassDef):
                    methods = []
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef):
                            methods.append(item.name)

                    classes.append({
                        "name": node.name,
                        "bases": [ast.unparse(base) for base in node.bases],
                        "methods": methods,
                        "docstring": ast.get_docstring(node)
                    })

            state["parsed_code"] = {
                "content": content,
                "functions": functions,
                "classes": classes
            }
            state["source_file"] = str(target_path)
            state["status"] = "parsed"

            print(f"Parsed {len(functions)} functions, {len(classes)} classes")

        except Exception as e:
            state["error"] = f"Parse error: {e}"
            state["status"] = "error"

        return state

    async def _generate_tests_node(self, state: CodeAnalysisState) -> CodeAnalysisState:
        """生成测试用例"""
        parsed = state.get("parsed_code", {})
        options = state.get("options", {})
        test_framework = options.get("framework", "pytest")

        functions = parsed.get("functions", [])
        classes = parsed.get("classes", [])

        test_cases = []
        imports_needed = ["pytest"] if test_framework == "pytest" else ["unittest"]
        fixtures_needed = []

        # 为每个函数生成测试
        for func in functions:
            # 跳过私有函数和特殊方法
            if func["name"].startswith("_"):
                continue

            test_case = self._generate_test_for_function(func, test_framework)
            test_cases.append(test_case)

        # 为每个类生成测试
        for cls in classes:
            for method in cls.get("methods", []):
                if not method.startswith("_"):
                    # 这里简化处理
                    pass

        state["test_suite"] = {
            "file_path": state.get("source_file", ""),
            "test_cases": test_cases,
            "imports_needed": imports_needed,
            "fixtures_needed": fixtures_needed
        }
        state["status"] = "generated"

        print(f"Generated {len(test_cases)} test cases")

        return state

    def _generate_test_for_function(self, func: Dict, framework: str) -> TestCase:
        """为单个函数生成测试"""
        name = func["name"]
        args = func["args"]

        if framework == "pytest":
            test_code = f'''async def test_{name}():
    """Test {name}"""
    # TODO: Implement test
    result = {name}(
        {", ".join([f"example_{arg}" for arg in args])}
    )
    assert result is not None
'''
        else:  # unittest
            test_code = f'''def test_{name}(self):
    """Test {name}"""
    # TODO: Implement test
    result = {name}(
        {", ".join([f"example_{arg}" for arg in args])}
    )
    self.assertIsNotNone(result)
'''

        return TestCase(
            name=f"test_{name}",
            description=f"Test the {name} function",
            test_code=test_code,
            setup_code=None,
            teardown_code=None,
            assertions=["assert result is not None"]
        )

    async def _write_test_file_node(self, state: CodeAnalysisState) -> CodeAnalysisState:
        """写入测试文件"""
        test_suite = state.get("test_suite", {})
        source_file = state.get("source_file", "")

        if not source_file:
            state["status"] = "error"
            state["error"] = "No source file"
            return state

        # 生成测试文件路径
        source_path = Path(source_file)
        test_dir = source_path.parent / "tests"
        test_dir.mkdir(exist_ok=True)

        test_file_name = f"test_{source_path.stem}.py"
        test_file_path = test_dir / test_file_name

        # 生成测试文件内容
        content = self._generate_test_file_content(test_suite, source_path.stem)

        # 写入文件
        with open(test_file_path, 'w', encoding='utf-8') as f:
            f.write(content)

        state["test_file_path"] = str(test_file_path)
        state["status"] = "success"
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        print(f"Test file written: {test_file_path}")

        return state

    def _generate_test_file_content(self, test_suite: Dict, module_name: str) -> str:
        """生成测试文件内容"""
        lines = [
            '"""',
            f'Tests for {module_name}',
            '"""',
            '',
            'import pytest',
            f'import sys',
            f'from pathlib import Path',
            '',
            f'# Add parent directory to path',
            f'sys.path.insert(0, str(Path(__file__).parent.parent))',
            '',
        ]

        # 导入被测试模块
        lines.append(f'from {module_name} import (')
        # 这里简化处理
        lines.append('    # TODO: Add imports')
        lines.append(')')
        lines.append('')
        lines.append('')

        # 添加测试用例
        for test_case in test_suite.get("test_cases", []):
            lines.append(test_case["test_code"])
            lines.append('')

        return "\n".join(lines)

    async def generate_tests(
        self,
        target_path: str,
        options: Dict = None
    ) -> Dict[str, Any]:
        """生成测试用例"""
        input_data = {
            "target_path": target_path,
            "options": options or {}
        }

        print("=" * 50)
        print(f"{self.name}")
        print("=" * 50)
        print(f"Target: {target_path}")
        print("-" * 50)

        result = await self.execute(input_data)

        return result
