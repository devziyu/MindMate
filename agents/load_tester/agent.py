"""
负载测试器智能体

功能：
- 压力测试（stress）
- 性能测试（performance）
- 负载测试（load）
"""
import subprocess
import json
import time
from typing import Dict, Any, List
from datetime import datetime
from pathlib import Path
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType
from agents.shared.types import TestingState, LoadTestResult


class LoadTesterAgent(BaseAgent):
    """
    负载测试器智能体

    支持的操作（通过operation参数指定）：
    - stress: 压力测试
    - performance: 性能测试
    - load: 负载测试
    """

    def __init__(
        self,
        agent_id: str = "load_tester",
        name: str = "负载测试器",
        description: str = "运行压力测试和性能测试"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建负载测试工作流"""
        workflow = StateGraph(TestingState)

        workflow.add_node("prepare_test", self._prepare_test_node)
        workflow.add_node("execute_test", self._execute_test_node)
        workflow.add_node("analyze_metrics", self._analyze_metrics_node)
        workflow.add_node("generate_report", self._generate_report_node)

        workflow.set_entry_point("prepare_test")
        workflow.add_edge("prepare_test", "execute_test")
        workflow.add_edge("execute_test", "analyze_metrics")
        workflow.add_edge("analyze_metrics", "generate_report")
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

    async def _prepare_test_node(self, state: TestingState) -> TestingState:
        """准备测试环境"""
        operation = state.get("operation", "")
        options = state.get("options", {})

        print(f"Preparing {operation} test")

        # 验证目标URL
        target_url = options.get("target_url", "")
        if not target_url:
            # 尝试从配置文件读取
            state["error"] = "target_url is required"
            state["status"] = "error"
            return state

        # 准备结果目录
        results_dir = Path(state.get("target_path", ".")) / "test_results" / "load"
        results_dir.mkdir(parents=True, exist_ok=True)

        state["results_dir"] = str(results_dir)
        state["target_url"] = target_url
        state["status"] = "prepared"

        return state

    async def _execute_test_node(self, state: TestingState) -> TestingState:
        """执行负载测试"""
        operation = state.get("operation", "")
        target_path = state.get("target_path", ".")
        options = state.get("options", {})
        target_url = state.get("target_url", "")

        try:
            if operation == "stress":
                result = await self._run_stress_test(target_url, target_path, options)
            elif operation == "performance":
                result = await self._run_performance_test(target_url, target_path, options)
            elif operation == "load":
                result = await self._run_load_test(target_url, target_path, options)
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

    async def _run_stress_test(self, target_url: str, project_path: str, options: Dict) -> LoadTestResult:
        """运行压力测试"""
        print(f"Running stress test on {target_url}")

        # 压力测试参数
        max_users = options.get("max_users", 1000)
        spawn_rate = options.get("spawn_rate", 100)
        duration = options.get("duration", 60)

        return await self._run_locust_test(
            target_url,
            project_path,
            "stress",
            max_users,
            spawn_rate,
            duration
        )

    async def _run_performance_test(self, target_url: str, project_path: str, options: Dict) -> LoadTestResult:
        """运行性能测试"""
        print(f"Running performance test on {target_url}")

        # 性能测试参数
        max_users = options.get("max_users", 100)
        spawn_rate = options.get("spawn_rate", 10)
        duration = options.get("duration", 300)

        return await self._run_locust_test(
            target_url,
            project_path,
            "performance",
            max_users,
            spawn_rate,
            duration
        )

    async def _run_load_test(self, target_url: str, project_path: str, options: Dict) -> LoadTestResult:
        """运行负载测试"""
        print(f"Running load test on {target_url}")

        # 负载测试参数
        max_users = options.get("max_users", 500)
        spawn_rate = options.get("spawn_rate", 50)
        duration = options.get("duration", 120)

        return await self._run_locust_test(
            target_url,
            project_path,
            "load",
            max_users,
            spawn_rate,
            duration
        )

    async def _run_locust_test(
        self,
        target_url: str,
        project_path: str,
        test_type: str,
        max_users: int,
        spawn_rate: int,
        duration: int
    ) -> LoadTestResult:
        """使用Locust运行测试"""
        result: LoadTestResult = {
            "test_name": test_type,
            "concurrent_users": max_users,
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "avg_response_time": 0.0,
            "min_response_time": 0.0,
            "max_response_time": 0.0,
            "requests_per_second": 0.0,
            "error_rate": 0.0,
            "duration": float(duration)
        }

        try:
            # 检查是否有locustfile
            locustfile = options.get("locustfile", "locustfile.py")
            locustfile_path = Path(project_path) / locustfile

            if not locustfile_path.exists():
                # 创建默认的locustfile
                await self._create_default_locustfile(project_path, target_url)

            # 运行locust（headless模式）
            args = [
                "locust",
                "-f", locustfile,
                "--headless",
                "--host", target_url,
                "-u", str(max_users),
                "-r", str(spawn_rate),
                "-t", f"{duration}s",
                "--html", f"test_results/load/{test_type}_report.html",
                "--json"
            ]

            start_time = time.time()

            process = subprocess.run(
                args,
                cwd=project_path,
                capture_output=True,
                text=True,
                timeout=duration + 60
            )

            duration_actual = time.time() - start_time

            # 解析输出
            result = self._parse_locust_output(process.stdout, test_type, max_users, duration_actual)

        except subprocess.TimeoutExpired:
            print(f"Test timed out after {duration}s")
        except Exception as e:
            print(f"Failed to run Locust test: {e}")

        return result

    async def _create_default_locustfile(self, project_path: str, target_url: str) -> None:
        """创建默认的Locust测试文件"""
        locustfile_content = '''
from locust import HttpUser, task, between

class QuicktestUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def index_page(self):
        self.client.get("/")

    @task(3)
    def about_page(self):
        self.client.get("/about")
'''

        locustfile_path = Path(project_path) / "locustfile.py"
        with open(locustfile_path, 'w') as f:
            f.write(locustfile_content)

        print(f"Created default locustfile: {locustfile_path}")

    def _parse_locust_output(self, output: str, test_name: str, users: int, duration: float) -> LoadTestResult:
        """解析Locust输出"""
        result: LoadTestResult = {
            "test_name": test_name,
            "concurrent_users": users,
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "avg_response_time": 0.0,
            "min_response_time": 0.0,
            "max_response_time": 0.0,
            "requests_per_second": 0.0,
            "error_rate": 0.0,
            "duration": duration
        }

        lines = output.split("\n")

        for line in lines:
            # 解析请求统计
            if "Total requests" in line:
                try:
                    result["total_requests"] = int(line.split(":")[1].strip())
                except:
                    pass

            # 解析响应时间
            if "Response time" in line or "ms" in line:
                try:
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if "avg" in part.lower():
                            result["avg_response_time"] = float(parts[i + 1].replace("ms", ""))
                        elif "min" in part.lower():
                            result["min_response_time"] = float(parts[i + 1].replace("ms", ""))
                        elif "max" in part.lower():
                            result["max_response_time"] = float(parts[i + 1].replace("ms", ""))
                except:
                    pass

            # 解析RPS
            if "RPS" in line or "requests/s" in line:
                try:
                    parts = line.split()
                    for part in parts:
                        if part.replace(".", "").isdigit():
                            result["requests_per_second"] = float(part)
                            break
                except:
                    pass

            # 解析错误率
            if "failure" in line.lower() or "error" in line.lower():
                try:
                    parts = line.split()
                    for part in parts:
                        if "%" in part:
                            result["error_rate"] = float(part.replace("%", ""))
                            break
                except:
                    pass

            # 解析成功/失败请求数
            if "Success" in line or "Fail" in line:
                try:
                    parts = line.split("|")
                    if len(parts) >= 2:
                        result["successful_requests"] = int(parts[0].strip().split()[-1])
                        result["failed_requests"] = int(parts[1].strip().split()[-1])
                except:
                    pass

        # 计算总请求数
        if result["total_requests"] == 0:
            result["total_requests"] = result["successful_requests"] + result["failed_requests"]

        # 计算RPS（如果未获取）
        if result["requests_per_second"] == 0 and duration > 0:
            result["requests_per_second"] = result["total_requests"] / duration

        # 计算错误率（如果未获取）
        if result["error_rate"] == 0 and result["total_requests"] > 0:
            result["error_rate"] = (result["failed_requests"] / result["total_requests"]) * 100

        return result

    async def _analyze_metrics_node(self, state: TestingState) -> TestingState:
        """分析测试指标"""
        test_result = state.get("test_result")

        if test_result:
            # 计算性能评分
            error_rate = test_result["error_rate"]
            avg_response = test_result["avg_response_time"]
            rps = test_result["requests_per_second"]

            # 简单的性能评分
            score = 100
            if error_rate > 5:
                score -= 20
            if error_rate > 10:
                score -= 30
            if avg_response > 1000:
                score -= 20
            if rps < 10:
                score -= 10

            test_result["performance_score"] = max(0, score)

            # 判断是否通过
            test_result["passed"] = (
                error_rate < 1.0 and
                avg_response < 500 and
                test_result["failed_requests"] == 0
            )

            state["metrics"] = {
                "performance_score": score,
                "passed": test_result["passed"],
                "recommendations": self._generate_recommendations(test_result)
            }

        state["status"] = "analyzed"
        return state

    def _generate_recommendations(self, result: LoadTestResult) -> List[str]:
        """生成优化建议"""
        recommendations = []

        if result["error_rate"] > 5:
            recommendations.append("错误率较高，建议检查服务器日志和错误处理")

        if result["avg_response_time"] > 1000:
            recommendations.append("平均响应时间过长，建议优化数据库查询或添加缓存")

        if result["max_response_time"] > 5000:
            recommendations.append("最大响应时间过长，存在性能瓶颈")

        if result["requests_per_second"] < 10:
            recommendations.append("吞吐量较低，建议检查服务器资源")

        if result["failed_requests"] > 0:
            recommendations.append(f"存在{result['failed_requests']}个失败请求，需要调查原因")

        if not recommendations:
            recommendations.append("系统性能良好，继续保持")

        return recommendations

    async def _generate_report_node(self, state: TestingState) -> TestingState:
        """生成测试报告"""
        test_result = state.get("test_result")
        metrics = state.get("metrics", {})

        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if test_result:
            print(f"\nLoad Test Results:")
            print(f"Test: {test_result['test_name']}")
            print(f"Users: {test_result['concurrent_users']}")
            print(f"Requests: {test_result['total_requests']} ({test_result['successful_requests']} success, {test_result['failed_requests']} failed)")
            print(f"Response Time: avg={test_result['avg_response_time']:.2f}ms, min={test_result['min_response_time']:.2f}ms, max={test_result['max_response_time']:.2f}ms")
            print(f"RPS: {test_result['requests_per_second']:.2f}")
            print(f"Error Rate: {test_result['error_rate']:.2f}%")
            print(f"Duration: {test_result['duration']:.2f}s")

            if metrics:
                print(f"\nPerformance Score: {metrics.get('performance_score', 0)}/100")
                print(f"Passed: {metrics.get('passed', False)}")

                recommendations = metrics.get("recommendations", [])
                if recommendations:
                    print("\nRecommendations:")
                    for rec in recommendations:
                        print(f"  - {rec}")

        return state

    async def execute(
        self,
        operation: str,
        target_path: str = ".",
        test_type: str = "",
        options: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        执行负载测试

        Args:
            operation: 操作类型 (stress/performance/load)
            target_path: 项目路径
            test_type: 测试类型（可选）
            options: 测试选项（必须包含target_url）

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
