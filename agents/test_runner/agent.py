"""
测试运行器智能体 - 合并多种测试功能

功能：
- 单元测试（unit）
- 集成测试（integration）
- API测试（api）
- 覆盖率分析（coverage）
"""
import subprocess
import json
from typing import Dict, Any, List
from datetime import datetime
from pathlib import Path
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType
from agents.shared.types import TestingState, TestResult, TestSuiteResult


class TestRunnerAgent(BaseAgent):
    """
    测试运行器智能体

    支持的操作（通过operation参数指定）：
    - unit: 运行单元测试
    - integration: 运行集成测试
    - api: 运行API测试
    - coverage: 分析代码覆盖率
    """

    def __init__(
        self,
        agent_id: str = "test_runner",
        name: str = "测试运行器",
        description: str = "运行单元测试、集成测试、API测试并分析覆盖率"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建测试运行工作流"""
        workflow = StateGraph(TestingState)

        workflow.add_node("discover_tests", self._discover_tests_node)
        workflow.add_node("execute_tests", self._execute_tests_node)
        workflow.add_node("analyze_results", self._analyze_results_node)

        workflow.set_entry_point("discover_tests")
        workflow.add_edge("discover_tests", "execute_tests")
        workflow.add_edge("execute_tests", "analyze_results")
        workflow.add_edge("analyze_results", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "operation": "",
            "target_path": "",
            "test_type": "",
            "options": {},
            "results": [],
            "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": None,
            "status": "idle",
            "error": None
        }

    async def _discover_tests_node(self, state: TestingState) -> TestingState:
        """发现测试文件"""
        target_path = Path(state.get("target_path", "."))
        test_type = state.get("test_type", "")
        operation = state.get("operation", "")

        if not target_path.exists():
            state["error"] = f"Path not found: {target_path}"
            state["status"] = "error"
            return state

        # 根据测试类型确定测试文件位置
        test_patterns = self._get_test_patterns(operation, test_type)

        test_files = []
        for pattern in test_patterns:
            test_files.extend(target_path.rglob(pattern))

        state["test_files"] = [str(f) for f in test_files]
        state["total_tests"] = len(test_files)
        state["status"] = "discovered"

        print(f"Discovered {len(test_files)} test files")
        return state

    async def _execute_tests_node(self, state: TestingState) -> TestingState:
        """执行测试"""
        operation = state.get("operation", "")
        target_path = state.get("target_path", ".")
        options = state.get("options", {})

        try:
            if operation == "unit":
                result = await self._run_unit_tests(target_path, options)
            elif operation == "integration":
                result = await self._run_integration_tests(target_path, options)
            elif operation == "api":
                result = await self._run_api_tests(target_path, options)
            elif operation == "coverage":
                result = await self._run_coverage_analysis(target_path, options)
            else:
                state["error"] = f"Unknown operation: {operation}"
                state["status"] = "error"
                return state

            state["test_result"] = result
            state["status"] = "executed"

        except Exception as e:
            state["error"] = f"Test execution failed: {e}"
            state["status"] = "error"

        return state

    async def _run_unit_tests(self, target_path: str, options: Dict) -> TestSuiteResult:
        """运行单元测试"""
        framework = options.get("framework", "pytest")
        verbose = options.get("verbose", False)
        filter_pattern = options.get("filter", "")

        print(f"Running unit tests with {framework}")

        if framework == "pytest":
            return await self._run_pytest(target_path, "unit", verbose, filter_pattern)
        elif framework == "unittest":
            return await self._run_unittest(target_path, "unit", verbose)
        else:
            raise ValueError(f"Unsupported framework: {framework}")

    async def _run_integration_tests(self, target_path: str, options: Dict) -> TestSuiteResult:
        """运行集成测试"""
        framework = options.get("framework", "pytest")
        verbose = options.get("verbose", False)
        filter_pattern = options.get("filter", "")

        print(f"Running integration tests with {framework}")

        # 集成测试通常需要更长超时
        timeout = options.get("timeout", 300)

        if framework == "pytest":
            return await self._run_pytest(target_path, "integration", verbose, filter_pattern, timeout)
        else:
            return await self._run_pytest(target_path, "integration", verbose, filter_pattern, timeout)

    async def _run_api_tests(self, target_path: str, options: Dict) -> TestSuiteResult:
        """运行API测试"""
        base_url = options.get("base_url", "http://localhost:8000")
        verbose = options.get("verbose", False)

        print(f"Running API tests against {base_url}")

        # API测试通常使用pytest
        env_vars = options.get("env", {})
        env_vars.setdefault("API_BASE_URL", base_url)

        return await self._run_pytest(target_path, "api", verbose, "", env_vars=env_vars)

    async def _run_coverage_analysis(self, target_path: str, options: Dict) -> TestSuiteResult:
        """运行覆盖率分析"""
        framework = options.get("framework", "pytest")
        min_coverage = options.get("min_coverage", 80)
        report_format = options.get("report_format", "term")

        print(f"Running coverage analysis (min: {min_coverage}%)")

        # 运行带覆盖率的测试
        result = await self._run_pytest(
            target_path,
            "all",
            verbose=True,
            filter_pattern="",
            coverage=True,
            min_coverage=min_coverage
        )

        # 生成覆盖率报告
        await self._generate_coverage_report(target_path, report_format)

        return result

    async def _run_pytest(
        self,
        target_path: str,
        test_type: str,
        verbose: bool,
        filter_pattern: str,
        timeout: int = 60,
        coverage: bool = False,
        min_coverage: float = 0,
        env_vars: Dict = None
    ) -> TestSuiteResult:
        """使用pytest运行测试"""
        args = ["pytest"]

        # 添加覆盖率参数
        if coverage:
            args.extend([
                "--cov=.",
                f"--cov-fail-under={min_coverage}",
                "--cov-report=term-missing"
            ])

        # 添加详细输出
        if verbose:
            args.append("-v")

        # 添加超时
        args.extend(["-p", "pytest_timeout", f"--timeout={timeout}"])

        # 添加过滤模式
        if filter_pattern:
            args.extend(["-k", filter_pattern])

        # 添加测试路径
        if test_type == "unit":
            test_dir = Path(target_path) / "tests" / "unit"
        elif test_type == "integration":
            test_dir = Path(target_path) / "tests" / "integration"
        elif test_type == "api":
            test_dir = Path(target_path) / "tests" / "api"
        else:
            test_dir = Path(target_path) / "tests"

        if test_dir.exists():
            args.append(str(test_dir))

        # 运行测试
        env = env_vars or {}
        result = subprocess.run(
            args,
            cwd=target_path,
            capture_output=True,
            text=True,
            env={**subprocess.os.environ, **env}
        )

        # 解析结果
        return self._parse_pytest_output(result, test_type)

    def _parse_pytest_output(self, result: subprocess.CompletedProcess, test_name: str) -> TestSuiteResult:
        """解析pytest输出"""
        output = result.stdout + result.stderr

        # 统计测试结果
        passed = output.count("PASSED")
        failed = output.count("FAILED")
        errors = output.count("ERROR")
        skipped = output.count("SKIPPED")

        # 提取持续时间
        duration = 0.0
        for line in output.split("\n"):
            if "seconds" in line.lower():
                try:
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if part.replace(".", "").isdigit():
                            duration = float(part)
                            break
                except:
                    pass

        # 提取覆盖率
        coverage = None
        if "coverage" in output.lower():
            for line in output.split("\n"):
                if "TOTAL" in line and "%" in line:
                    try:
                        parts = line.split()
                        for part in parts:
                            if "%" in part:
                                coverage = float(part.replace("%", ""))
                                break
                    except:
                        pass

        # 收集失败的测试
        failed_tests = []
        for line in output.split("\n"):
            if "FAILED" in line and "::" in line:
                failed_tests.append({
                    "test_name": line.split("FAILED")[-1].strip(),
                    "status": "failed",
                    "error_message": "Check output for details"
                })

        suite_result: TestSuiteResult = {
            "suite_name": test_name,
            "total_tests": passed + failed + errors + skipped,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "errors": errors,
            "duration": duration,
            "results": failed_tests,
            "coverage_percent": coverage
        }

        return suite_result

    async def _run_unittest(self, target_path: str, test_type: str, verbose: bool) -> TestSuiteResult:
        """使用unittest运行测试"""
        args = ["python", "-m", "unittest", "discover", "-s", "tests"]

        if verbose:
            args.append("-v")

        result = subprocess.run(
            args,
            cwd=target_path,
            capture_output=True,
            text=True
        )

        output = result.stdout + result.stderr

        # 解析unittest输出
        lines = output.split("\n")

        passed = 0
        failed = 0
        errors = 0
        skipped = 0

        for line in lines:
            if "OK" in line:
                parts = line.split()
                for part in parts:
                    if "test" in part.lower():
                        try:
                            passed = int(part.split()[0])
                        except:
                            pass

        suite_result: TestSuiteResult = {
            "suite_name": test_type,
            "total_tests": passed + failed + errors + skipped,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "errors": errors,
            "duration": 0.0,
            "results": [],
            "coverage_percent": None
        }

        return suite_result

    async def _generate_coverage_report(self, target_path: str, report_format: str) -> None:
        """生成覆盖率报告"""
        if report_format == "html":
            subprocess.run(
                ["coverage", "html", "-d", "htmlcov"],
                cwd=target_path,
                capture_output=True
            )
            print(f"Coverage report generated: {Path(target_path) / 'htmlcov' / 'index.html'}")
        elif report_format == "xml":
            subprocess.run(
                ["coverage", "xml"],
                cwd=target_path,
                capture_output=True
            )
            print(f"Coverage report generated: {Path(target_path) / 'coverage.xml'}")

    def _get_test_patterns(self, operation: str, test_type: str) -> List[str]:
        """获取测试文件模式"""
        patterns = []

        if operation == "unit":
            patterns.extend(["test_*.py", "*_test.py", "tests/unit/**/*.py"])
        elif operation == "integration":
            patterns.extend(["tests/integration/**/*.py"])
        elif operation == "api":
            patterns.extend(["tests/api/**/*.py", "test_api*.py"])
        elif operation == "coverage":
            patterns.extend(["test_*.py", "*_test.py"])
        else:
            patterns.extend(["test_*.py", "*_test.py", "tests/**/*.py"])

        return patterns

    async def _analyze_results_node(self, state: TestingState) -> TestingState:
        """分析测试结果"""
        test_result = state.get("test_result")

        if test_result:
            total = test_result["total_tests"]
            passed = test_result["passed"]
            failed = test_result["failed"]
            coverage = test_result.get("coverage_percent")

            print(f"\nTest Results:")
            print(f"Total: {total}")
            print(f"Passed: {passed}")
            print(f"Failed: {failed}")

            if coverage:
                print(f"Coverage: {coverage:.1f}%")

            # 判断总体状态
            if failed > 0 or test_result["errors"] > 0:
                state["status"] = "failed"
            else:
                state["status"] = "success"

        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return state

    async def execute(
        self,
        operation: str,
        target_path: str = ".",
        test_type: str = "",
        options: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        执行测试

        Args:
            operation: 操作类型 (unit/integration/api/coverage)
            target_path: 项目路径
            test_type: 测试类型（可选，用于过滤）
            options: 测试选项

        Returns:
            测试结果
        """
        input_data = {
            "operation": operation,
            "target_path": target_path,
            "test_type": test_type,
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
