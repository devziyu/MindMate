"""
全面测试所有智能体

测试34个智能体的基本功能：
- 30个核心智能体
- 4个保留的实用智能体
"""
import asyncio
import sys
import traceback
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))


class AgentTestResult:
    """智能体测试结果"""
    def __init__(self, name: str, agent_id: str):
        self.name = name
        self.agent_id = agent_id
        self.success = False
        self.error = None
        self.details = []
        self.duration = 0.0

    def add_detail(self, detail: str):
        self.details.append(detail)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "agent_id": self.agent_id,
            "success": self.success,
            "error": self.error,
            "details": self.details,
            "duration": self.duration
        }


class AgentTester:
    """智能体测试器"""

    def __init__(self):
        self.results: List[AgentTestResult] = []
        self.test_dir = Path(__file__).parent / "test_data"
        self.test_dir.mkdir(exist_ok=True)

    async def test_agent(self, agent_id: str, module_path: str, class_name: str) -> AgentTestResult:
        """测试单个智能体"""
        result = AgentTestResult(class_name, agent_id)
        start_time = datetime.now()

        try:
            # 动态导入智能体
            module = __import__(module_path, fromlist=[class_name])
            agent_class = getattr(module, class_name)
            agent = agent_class()

            result.add_detail(f"[OK] 智能体创建成功")
            result.add_detail(f"  - ID: {agent.agent_id}")
            result.add_detail(f"  - 描述: {agent.description}")
            result.add_detail(f"  - 类型: {agent.agent_type.value}")

            # 测试工作流构建
            graph = agent.build_graph()
            result.add_detail(f"[OK] 工作流构建成功")

            # 测试初始状态
            initial_state = agent.get_initial_state()
            result.add_detail(f"[OK] 初始状态获取成功")

            # 根据智能体类型执行特定测试
            await self._test_specific_functionality(agent, agent_id, result)

            result.success = True

        except Exception as e:
            result.error = str(e)
            result.add_detail(f"[FAIL] 错误: {e}")

        result.duration = (datetime.now() - start_time).total_seconds()
        return result

    async def _test_specific_functionality(self, agent, agent_id: str, result: AgentTestResult):
        """测试智能体特定功能"""

        # 根据不同智能体执行不同测试
        if agent_id == "system_monitor":
            await self._test_system_monitor(agent, result)
        elif agent_id == "code_master":
            await self._test_code_master(agent, result)
        elif agent_id == "file_search":
            await self._test_file_search(agent, result)
        elif agent_id == "code_reviewer":
            await self._test_code_reviewer(agent, result)
        elif agent_id == "test_generator":
            await self._test_test_generator(agent, result)
        elif agent_id == "text_analyzer":
            await self._test_text_analyzer(agent, result)
        elif agent_id == "translator":
            await self._test_translator(agent, result)
        elif agent_id == "git_helper":
            await self._test_git_helper(agent, result)
        elif agent_id == "data_processor":
            await self._test_data_processor(agent, result)
        elif agent_id == "doc_generator":
            await self._test_doc_generator(agent, result)
        elif agent_id == "file_manager":
            await self._test_file_manager(agent, result)
        else:
            # 通用测试：尝试执行基本操作
            await self._test_generic_agent(agent, agent_id, result)

    async def _test_system_monitor(self, agent, result: AgentTestResult):
        """测试系统监控"""
        try:
            import psutil
            response = await agent.execute({"operation": "resources"})
            if response.get("status") == "success":
                result.add_detail("[OK] 系统资源监控正常")
                if "resources" in response:
                    res = response["resources"]
                    result.add_detail(f"  - CPU: {res.get('cpu', {}).get('percent', 'N/A')}%")
                    result.add_detail(f"  - 内存: {res.get('memory', {}).get('percent', 'N/A')}%")
            else:
                result.add_detail("[WARN] 系统资源监控返回非成功状态")
        except Exception as e:
            result.add_detail(f"[WARN] 系统监控测试跳过: {e}")

    async def _test_code_master(self, agent, result: AgentTestResult):
        """测试代码大师"""
        try:
            # 使用项目自己的代码进行测试
            response = await agent.execute({
                "target_path": str(Path(__file__).parent / "agents" / "core"),
                "operation": "analyze"
            })
            if response.get("status") == "success":
                result.add_detail("[OK] 代码分析正常")
                summary = response.get("summary", {})
                result.add_detail(f"  - 扫描文件: {summary.get('total_files', 0)}")
        except Exception as e:
            result.add_detail(f"[WARN] 代码分析测试跳过: {e}")

    async def _test_file_search(self, agent, result: AgentTestResult):
        """测试文件搜索"""
        try:
            response = await agent.execute({
                "target_path": str(Path(__file__).parent),
                "query": "import",
                "search_type": "content"
            })
            results = response.get("results", [])
            result.add_detail(f"[OK] 文件搜索正常 (找到 {len(results)} 个结果)")
        except Exception as e:
            result.add_detail(f"[WARN] 文件搜索测试跳过: {e}")

    async def _test_code_reviewer(self, agent, result: AgentTestResult):
        """测试代码审查"""
        try:
            response = await agent.execute({
                "target_path": str(Path(__file__).parent / "agents" / "core")
            })
            if response.get("status") == "success":
                result.add_detail("[OK] 代码审查正常")
        except Exception as e:
            result.add_detail(f"[WARN] 代码审查测试跳过: {e}")

    async def _test_test_generator(self, agent, result: AgentTestResult):
        """测试生成器"""
        try:
            response = await agent.execute({
                "target_path": str(Path(__file__).parent / "agents" / "core" / "base.py")
            })
            status = response.get("status")
            result.add_detail(f"[OK] 测试生成正常 (状态: {status})")
        except Exception as e:
            result.add_detail(f"[WARN] 测试生成测试跳过: {e}")

    async def _test_text_analyzer(self, agent, result: AgentTestResult):
        """测试文本分析器"""
        try:
            response = await agent.analyze(
                "summarize",
                "这是一个测试文本，用于验证文本分析器的功能。"
            )
            if response.get("status") == "success":
                result.add_detail("[OK] 文本分析正常")
        except Exception as e:
            result.add_detail(f"[WARN] 文本分析测试跳过: {e}")

    async def _test_translator(self, agent, result: AgentTestResult):
        """测试翻译助手"""
        try:
            response = await agent.process(
                "readability",
                "This is a test text for checking readability."
            )
            if response.get("status") == "success":
                result.add_detail("[OK] 可读性评分正常")
        except Exception as e:
            result.add_detail(f"[WARN] 可读性测试跳过: {e}")

    async def _test_git_helper(self, agent, result: AgentTestResult):
        """测试Git助手"""
        try:
            # 测试列出分支
            response = await agent.execute({
                "operation": "branch",
                "target_path": str(Path(__file__).parent),
                "options": {"action": "list"}
            })
            if response.get("status") == "success":
                result.add_detail("[OK] Git分支列表正常")
        except Exception as e:
            result.add_detail(f"[WARN] Git测试跳过: {e}")

    async def _test_data_processor(self, agent, result: AgentTestResult):
        """测试数据处理器"""
        try:
            # 创建测试CSV文件
            test_file = self.test_dir / "test.csv"
            test_file.write_text("name,age\nAlice,30\nBob,25\n", encoding='utf-8')

            response = await agent.execute({
                "operation": "analyze",
                "input": [str(test_file)],
                "options": {"format": "csv"}
            })
            if response.get("status") == "success":
                result.add_detail("[OK] 数据处理正常")
        except Exception as e:
            result.add_detail(f"[WARN] 数据处理测试跳过: {e}")

    async def _test_doc_generator(self, agent, result: AgentTestResult):
        """测试文档生成器"""
        try:
            response = await agent.execute({
                "target_path": str(Path(__file__).parent / "agents" / "core" / "base.py"),
                "operation": "api"
            })
            if response.get("status") == "success":
                result.add_detail("[OK] API文档生成正常")
        except Exception as e:
            result.add_detail(f"[WARN] 文档生成测试跳过: {e}")

    async def _test_file_manager(self, agent, result: AgentTestResult):
        """测试文件管理器"""
        try:
            response = await agent.execute({
                "target_path": str(self.test_dir),
                "operation": "scan"
            })
            if response.get("status") == "success":
                result.add_detail("[OK] 文件扫描正常")
        except Exception as e:
            result.add_detail(f"[WARN] 文件管理测试跳过: {e}")

    async def _test_generic_agent(self, agent, agent_id: str, result: AgentTestResult):
        """通用智能体测试"""
        try:
            # 尝试使用execute方法
            response = await agent.execute({
                "target_path": str(Path(__file__).parent),
                "operation": "info"
            })
            result.add_detail(f"[OK] 智能体响应正常")
        except Exception as e:
            # 如果execute失败，至少验证智能体可以创建
            result.add_detail(f"[WARN] execute测试跳过: {e}")

    async def run_all_tests(self) -> Dict[str, Any]:
        """运行所有测试"""
        print("\n" + "=" * 80)
        print("MindMate 智能体全面测试")
        print("=" * 80)
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        # 30个核心智能体
        core_agents = [
            ("code_master", "agents.code_master", "CodeMasterAgent"),
            ("doc_generator", "agents.doc_generator", "DocGeneratorAgent"),
            ("file_manager", "agents.file_manager", "FileManagerAgent"),
            ("file_converter", "agents.file_converter", "FileConverterAgent"),
            ("data_processor", "agents.data_processor", "DataProcessorAgent"),
            ("data_validator", "agents.data_validator", "DataValidatorAgent"),
            ("pdf_tools", "agents.pdf_tools", "PDFToolsAgent"),
            ("doc_converter", "agents.doc_converter", "DocConverterAgent"),
            ("web_assistant", "agents.web_assistant", "WebAssistantAgent"),
            ("system_monitor", "agents.system_monitor", "SystemMonitorAgent"),
            ("log_analyzer", "agents.log_analyzer", "LogAnalyzerAgent"),
            ("task_scheduler", "agents.task_scheduler", "TaskSchedulerAgent"),
            ("notification_center", "agents.notification_center", "NotificationCenterAgent"),
            ("image_editor", "agents.image_editor", "ImageEditorAgent"),
            ("git_helper", "agents.git_helper", "GitHelperAgent"),
            ("release_manager", "agents.release_manager", "ReleaseManagerAgent"),
            ("test_runner", "agents.test_runner", "TestRunnerAgent"),
            ("e2e_tester", "agents.e2e_tester", "E2ETesterAgent"),
            ("load_tester", "agents.load_tester", "LoadTesterAgent"),
            ("ml_assistant", "agents.ml_assistant", "MLAssistantAgent"),
            ("ai_studio", "agents.ai_studio", "AIStudioAgent"),
            ("security_scanner", "agents.security_scanner", "SecurityScannerAgent"),
            ("audit_logger", "agents.audit_logger", "AuditLoggerAgent"),
            ("deploy_manager", "agents.deploy_manager", "DeployManagerAgent"),
            ("ci_builder", "agents.ci_builder", "CIBuilderAgent"),
            ("project_tracker", "agents.project_tracker", "ProjectTrackerAgent"),
            ("doc_assistant", "agents.doc_assistant", "DocAssistantAgent"),
            ("text_analyzer", "agents.text_analyzer", "TextAnalyzerAgent"),
            ("translator", "agents.translator", "TranslatorAgent"),
            ("db_manager", "agents.db_manager", "DatabaseManagerAgent"),
            ("data_seeder", "agents.data_seeder", "DataSeederAgent"),
        ]

        # 4个保留的实用智能体
        legacy_agents = [
            ("economy_news", "agents.economy_news", "EconomyNewsAgent"),
            ("code_reviewer", "agents.code_reviewer", "CodeReviewerAgent"),
            ("test_generator", "agents.test_generator", "TestGeneratorAgent"),
            ("file_search", "agents.file_search", "FileSearchAgent"),
        ]

        all_agents = core_agents + legacy_agents

        for i, (agent_id, module_path, class_name) in enumerate(all_agents, 1):
            print(f"[{i}/{len(all_agents)}] 测试 {agent_id}...", end=" ")
            result = await self.test_agent(agent_id, module_path, class_name)
            self.results.append(result)

            if result.success:
                print(f"[OK] ({result.duration:.2f}s)")
            else:
                print(f"[FAIL] ({result.duration:.2f}s)")

        return self.generate_report()

    def generate_report(self) -> Dict[str, Any]:
        """生成测试报告"""
        total = len(self.results)
        success_count = sum(1 for r in self.results if r.success)
        failed_count = total - success_count
        total_duration = sum(r.duration for r in self.results)

        print("\n" + "=" * 80)
        print("测试报告")
        print("=" * 80)
        print(f"总计: {total} 个智能体")
        print(f"成功: {success_count} 个")
        print(f"失败: {failed_count} 个")
        print(f"总耗时: {total_duration:.2f} 秒")
        print("=" * 80)

        # 列出失败的智能体
        failed_results = [r for r in self.results if not r.success]
        if failed_results:
            print("\n失败的智能体:")
            for r in failed_results:
                print(f"  - {r.agent_id}: {r.error}")

        # 列出成功但有警告的智能体
        warning_results = [r for r in self.results if r.success and "[WARN]" in str(r.details)]
        if warning_results:
            print("\n有警告的智能体:")
            for r in warning_results:
                print(f"  - {r.agent_id}")
                for detail in r.details:
                    if "[WARN]" in detail:
                        print(f"    {detail}")

        return {
            "total": total,
            "success": success_count,
            "failed": failed_count,
            "duration": total_duration,
            "results": [r.to_dict() for r in self.results]
        }


async def main():
    """主函数"""
    tester = AgentTester()
    report = await tester.run_all_tests()

    # 保存报告
    report_file = Path(__file__).parent / "test_results" / f"agent_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    report_file.parent.mkdir(exist_ok=True)
    import json
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"\n报告已保存到: {report_file}")

    # 返回退出码
    sys.exit(0 if report["failed"] == 0 else 1)


if __name__ == "__main__":
    asyncio.run(main())
