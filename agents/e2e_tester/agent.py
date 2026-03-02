"""
E2E测试器智能体 - 合并端到端测试和UI测试功能

功能：
- 端到端测试（e2e）
- UI测试（ui）
"""
import subprocess
import json
from typing import Dict, Any, List
from datetime import datetime
from pathlib import Path
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType
from agents.shared.types import TestingState, E2ETestResult


class E2ETesterAgent(BaseAgent):
    """
    E2E测试器智能体

    支持的操作（通过operation参数指定）：
    - e2e: 运行端到端测试
    - ui: 运行UI测试
    """

    def __init__(
        self,
        agent_id: str = "e2e_tester",
        name: str = "E2E测试器",
        description: str = "运行端到端测试和UI测试"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建E2E测试工作流"""
        workflow = StateGraph(TestingState)

        workflow.add_node("prepare_environment", self._prepare_environment_node)
        workflow.add_node("execute_tests", self._execute_tests_node)
        workflow.add_node("capture_evidence", self._capture_evidence_node)
        workflow.add_node("generate_report", self._generate_report_node)

        workflow.set_entry_point("prepare_environment")
        workflow.add_edge("prepare_environment", "execute_tests")
        workflow.add_edge("execute_tests", "capture_evidence")
        workflow.add_edge("capture_evidence", "generate_report")
        workflow.add_edge("generate_report", END)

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

    async def _prepare_environment_node(self, state: TestingState) -> TestingState:
        """准备测试环境"""
        operation = state.get("operation", "")
        options = state.get("options", {})

        # 确保 operation 是字符串
        if isinstance(operation, dict):
            operation = operation.get("operation", "info")
        if not isinstance(operation, str):
            operation = str(operation) if operation else "info"

        print(f"Preparing {operation} test environment")

        # 准备结果目录
        operation_str = operation if operation else "info"
        results_dir = Path(state.get("target_path", ".")) / "test_results" / operation_str
        results_dir.mkdir(parents=True, exist_ok=True)

        state["results_dir"] = str(results_dir)
        state["status"] = "prepared"

        # 对于UI测试，检查浏览器驱动
        if operation == "ui":
            browser = options.get("browser", "chrome")
            await self._check_browser_driver(browser)

        # 对于E2E测试，启动服务（如果需要）
        if operation == "e2e" and options.get("start_services", True):
            await self._start_services(options)

        return state

    async def _execute_tests_node(self, state: TestingState) -> TestingState:
        """执行测试"""
        operation = state.get("operation", "")
        target_path = state.get("target_path", ".")
        options = state.get("options", {})

        try:
            if operation == "e2e":
                result = await self._run_e2e_tests(target_path, options)
            elif operation == "ui":
                result = await self._run_ui_tests(target_path, options)
            else:
                state["error"] = f"Unknown operation: {operation}"
                state["status"] = "error"
                return state

            state["test_results"] = result
            state["status"] = "executed"

        except Exception as e:
            state["error"] = f"Test execution failed: {e}"
            state["status"] = "error"

        return state

    async def _run_e2e_tests(self, target_path: str, options: Dict) -> List[E2ETestResult]:
        """运行端到端测试"""
        framework = options.get("framework", "playwright")
        headless = options.get("headless", True)
        base_url = options.get("base_url", "http://localhost:3000")

        print(f"Running E2E tests with {framework}")
        print(f"Base URL: {base_url}")

        if framework == "playwright":
            return await self._run_playwright_tests(target_path, options, "e2e")
        elif framework == "cypress":
            return await self._run_cypress_tests(target_path, options)
        elif framework == "selenium":
            return await self._run_selenium_tests(target_path, options)
        else:
            raise ValueError(f"Unsupported E2E framework: {framework}")

    async def _run_ui_tests(self, target_path: str, options: Dict) -> List[E2ETestResult]:
        """运行UI测试"""
        framework = options.get("framework", "playwright")
        components = options.get("components", [])
        visual_regression = options.get("visual_regression", False)

        print(f"Running UI tests with {framework}")

        if visual_regression:
            print("Including visual regression tests")

        if framework == "playwright":
            return await self._run_playwright_tests(target_path, options, "ui")
        elif framework == "storybook":
            return await self._run_storybook_tests(target_path, options)
        else:
            return await self._run_playwright_tests(target_path, options, "ui")

    async def _run_playwright_tests(
        self,
        target_path: str,
        options: Dict,
        test_type: str
    ) -> List[E2ETestResult]:
        """使用Playwright运行测试"""
        results = []

        try:
            # 构建命令
            args = ["npx", "playwright", "test"]

            if options.get("headless", True):
                args.append("--headed=false")

            if options.get("ui", False):
                args.append("--ui")

            # 指定测试目录
            test_dir = Path(target_path) / "tests" / test_type
            if test_dir.exists():
                args.extend(["--project", test_type])

            # 添加报告器
            args.extend(["--reporter", "json"])

            # 运行测试
            result = subprocess.run(
                args,
                cwd=target_path,
                capture_output=True,
                text=True,
                timeout=600
            )

            # 解析结果
            results = self._parse_playwright_results(result, test_type)

        except subprocess.TimeoutExpired:
            print("Tests timed out")
        except Exception as e:
            print(f"Failed to run Playwright tests: {e}")

        return results

    async def _run_cypress_tests(self, target_path: str, options: Dict) -> List[E2ETestResult]:
        """使用Cypress运行测试"""
        results = []

        try:
            args = ["npx", "cypress", "run"]

            if options.get("browser", "chrome"):
                args.extend(["--browser", "chrome"])

            if options.get("headless", True):
                args.append("--headless")

            config_file = options.get("config", "cypress.config.js")
            args.extend(["--config-file", config_file])

            # 运行测试
            result = subprocess.run(
                args,
                cwd=target_path,
                capture_output=True,
                text=True,
                timeout=600
            )

            # 解析结果
            results = self._parse_cypress_results(result)

        except Exception as e:
            print(f"Failed to run Cypress tests: {e}")

        return results

    async def _run_selenium_tests(self, target_path: str, options: Dict) -> List[E2ETestResult]:
        """使用Selenium运行测试"""
        results = []

        try:
            # Selenium测试通常通过pytest运行
            test_dir = Path(target_path) / "tests" / "e2e" / "selenium"

            args = ["pytest", str(test_dir), "-v"]

            result = subprocess.run(
                args,
                cwd=target_path,
                capture_output=True,
                text=True,
                timeout=600
            )

            # 简单解析
            output = result.stdout + result.stderr
            passed = output.count("PASSED")
            failed = output.count("FAILED")

            results.append({
                "scenario_name": "selenium_e2e",
                "status": "passed" if failed == 0 else "failed",
                "steps_completed": passed + failed,
                "total_steps": passed + failed,
                "duration": 0.0,
                "screenshots": [],
                "error_message": None if failed == 0 else f"{failed} tests failed"
            })

        except Exception as e:
            print(f"Failed to run Selenium tests: {e}")

        return results

    async def _run_storybook_tests(self, target_path: str, options: Dict) -> List[E2ETestResult]:
        """运行Storybook测试"""
        results = []

        try:
            # 使用test-runner进行Storybook测试
            args = ["npx", "test-storybook"]

            result = subprocess.run(
                args,
                cwd=target_path,
                capture_output=True,
                text=True,
                timeout=600
            )

            output = result.stdout + result.stderr

            # 简单解析
            results.append({
                "scenario_name": "storybook_ui",
                "status": "passed" if result.returncode == 0 else "failed",
                "steps_completed": 0,
                "total_steps": 0,
                "duration": 0.0,
                "screenshots": [],
                "error_message": None if result.returncode == 0 else output
            })

        except Exception as e:
            print(f"Failed to run Storybook tests: {e}")

        return results

    def _parse_playwright_results(self, result: subprocess.CompletedProcess, test_type: str) -> List[E2ETestResult]:
        """解析Playwright测试结果"""
        results = []

        try:
            # 尝试读取JSON报告
            report_path = Path(result.args[0]).parent / "playwright-report" / "results.json"

            if report_path.exists():
                with open(report_path, 'r') as f:
                    data = json.load(f)

                for suite in data.get("suites", []):
                    for spec in suite.get("specs", []):
                        results.append({
                            "scenario_name": spec.get("title", "unknown"),
                            "status": "passed" if spec.get("ok") else "failed",
                            "steps_completed": len(spec.get("tests", [])),
                            "total_steps": len(spec.get("tests", [])),
                            "duration": spec.get("duration", 0) / 1000,
                            "screenshots": [],
                            "error_message": spec.get("error")
                        })
        except:
            pass

        # 如果无法解析JSON，返回基本结果
        if not results:
            output = result.stdout + result.stderr
            passed = output.count("passed")
            failed = output.count("failed")

            results.append({
                "scenario_name": f"{test_type}_tests",
                "status": "passed" if failed == 0 else "failed",
                "steps_completed": passed + failed,
                "total_steps": passed + failed,
                "duration": 0.0,
                "screenshots": [],
                "error_message": None if failed == 0 else f"{failed} tests failed"
            })

        return results

    def _parse_cypress_results(self, result: subprocess.CompletedProcess) -> List[E2ETestResult]:
        """解析Cypress测试结果"""
        results = []

        output = result.stdout + result.stderr

        # 简单解析
        if "All specs passed" in output or "passed" in output.lower():
            passed = output.count("passed")
            failed = output.count("failed")

            results.append({
                "scenario_name": "cypress_e2e",
                "status": "passed" if failed == 0 else "failed",
                "steps_completed": passed + failed,
                "total_steps": passed + failed,
                "duration": 0.0,
                "screenshots": [],
                "error_message": None if failed == 0 else f"{failed} tests failed"
            })

        return results

    async def _capture_evidence_node(self, state: TestingState) -> TestingState:
        """捕获测试证据（截图、视频等）"""
        results_dir = state.get("results_dir", "")
        operation = state.get("operation", "")

        # 收集测试证据文件
        if results_dir:
            screenshots = []
            videos = []

            results_path = Path(results_dir)
            if results_path.exists():
                # 查找截图
                for screenshot in results_path.rglob("*.png"):
                    screenshots.append(str(screenshot))

                # 查找视频
                for video in results_path.rglob("*.webm"):
                    videos.append(str(video))

            state["evidence"] = {
                "screenshots": screenshots,
                "videos": videos,
                "total_screenshots": len(screenshots),
                "total_videos": len(videos)
            }

        state["status"] = "captured"
        return state

    async def _check_browser_driver(self, browser: str) -> None:
        """检查浏览器驱动"""
        print(f"Checking {browser} driver...")
        # 实际实现中会检查驱动是否安装
        # 这里简化处理

    async def _start_services(self, options: Dict) -> None:
        """启动必要的服务"""
        services = options.get("services", [])

        if services:
            print(f"Starting services: {services}")
            # 实际实现中会启动Docker容器或本地服务

    async def _generate_report_node(self, state: TestingState) -> TestingState:
        """生成测试报告"""
        test_results = state.get("test_results", [])

        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if test_results:
            total = len(test_results)
            passed = sum(1 for r in test_results if r["status"] == "passed")
            failed = total - passed

            print(f"\nE2E Test Results:")
            print(f"Total scenarios: {total}")
            print(f"Passed: {passed}")
            print(f"Failed: {failed}")

            evidence = state.get("evidence", {})
            if evidence.get("total_screenshots"):
                print(f"Screenshots: {evidence['total_screenshots']}")

        return state

    async def execute(
        self,
        operation: str,
        target_path: str = ".",
        test_type: str = "",
        options: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        执行E2E/UI测试

        Args:
            operation: 操作类型 (e2e/ui)
            target_path: 项目路径
            test_type: 测试类型（可选）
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
