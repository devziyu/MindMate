"""
MindMate - 主入口

精简版智能体系统，30个核心智能体。
"""
import sys
import argparse
import asyncio
from pathlib import Path
from typing import Dict, Optional
import importlib

# 添加项目根目录到 Python 路径
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from agents.economy_news import EconomyNewsAgent
from agents.code_reviewer import CodeReviewerAgent
from agents.test_generator import TestGeneratorAgent
from agents.file_search import FileSearchAgent
from agents.core import get_registry
from config.settings import settings


# 精简智能体注册表 (30个核心智能体)
CORE_AGENTS: Dict[str, tuple[str, str]] = {
    # 代码开发类 (2)
    "code_master": ("agents.code_master", "CodeMasterAgent"),
    "doc_generator": ("agents.doc_generator", "DocGeneratorAgent"),

    # 文件管理类 (2)
    "file_manager": ("agents.file_manager", "FileManagerAgent"),
    "file_converter": ("agents.file_converter", "FileConverterAgent"),

    # 数据处理类 (2)
    "data_processor": ("agents.data_processor", "DataProcessorAgent"),
    "data_validator": ("agents.data_validator", "DataValidatorAgent"),

    # 文档处理类 (2)
    "pdf_tools": ("agents.pdf_tools", "PDFToolsAgent"),
    "doc_converter": ("agents.doc_converter", "DocConverterAgent"),

    # Web自动化类 (1)
    "web_assistant": ("agents.web_assistant", "WebAssistantAgent"),

    # 系统管理类 (3)
    "system_monitor": ("agents.system_monitor", "SystemMonitorAgent"),
    "log_analyzer": ("agents.log_analyzer", "LogAnalyzerAgent"),
    "task_scheduler": ("agents.task_scheduler", "TaskSchedulerAgent"),

    # 通信类 (1)
    "notification_center": ("agents.notification_center", "NotificationCenterAgent"),

    # 图像处理类 (1)
    "image_editor": ("agents.image_editor", "ImageEditorAgent"),

    # 版本控制类 (2)
    "git_helper": ("agents.git_helper", "GitHelperAgent"),
    "release_manager": ("agents.release_manager", "ReleaseManagerAgent"),

    # 测试类 (3)
    "test_runner": ("agents.test_runner", "TestRunnerAgent"),
    "e2e_tester": ("agents.e2e_tester", "E2ETesterAgent"),
    "load_tester": ("agents.load_tester", "LoadTesterAgent"),

    # AI/ML类 (2)
    "ml_assistant": ("agents.ml_assistant", "MLAssistantAgent"),
    "ai_studio": ("agents.ai_studio", "AIStudioAgent"),

    # 安全类 (2)
    "security_scanner": ("agents.security_scanner", "SecurityScannerAgent"),
    "audit_logger": ("agents.audit_logger", "AuditLoggerAgent"),

    # DevOps类 (2)
    "deploy_manager": ("agents.deploy_manager", "DeployManagerAgent"),
    "ci_builder": ("agents.ci_builder", "CIBuilderAgent"),

    # 项目管理类 (2)
    "project_tracker": ("agents.project_tracker", "ProjectTrackerAgent"),
    "doc_assistant": ("agents.doc_assistant", "DocAssistantAgent"),

    # 文本处理类 (2)
    "text_analyzer": ("agents.text_analyzer", "TextAnalyzerAgent"),
    "translator": ("agents.translator", "TranslatorAgent"),

    # 数据库类 (2)
    "db_manager": ("agents.db_manager", "DatabaseManagerAgent"),
    "data_seeder": ("agents.data_seeder", "DataSeederAgent"),
}

# 保留的原有实用智能体
LEGACY_AGENTS: Dict[str, tuple[str, str]] = {
    "economy_news": ("agents.economy_news", "EconomyNewsAgent"),
    "code_reviewer": ("agents.code_reviewer", "CodeReviewerAgent"),
    "test_generator": ("agents.test_generator", "TestGeneratorAgent"),
    "file_search": ("agents.file_search", "FileSearchAgent"),
}

# 合并所有智能体
ALL_AGENTS = {**CORE_AGENTS, **LEGACY_AGENTS}


def load_agent(agent_id: str):
    """动态加载智能体"""
    if agent_id not in ALL_AGENTS:
        raise ValueError(f"未知智能体: {agent_id}")

    module_path, class_name = ALL_AGENTS[agent_id]

    try:
        module = importlib.import_module(module_path)
        agent_class = getattr(module, class_name)
        return agent_class()
    except ImportError as e:
        print(f"错误: 无法加载智能体 '{agent_id}': {e}")
        print(f"提示: 请确保模块 '{module_path}' 存在")
        sys.exit(1)
    except AttributeError as e:
        print(f"错误: 在模块 '{module_path}' 中找不到类 '{class_name}': {e}")
        sys.exit(1)


def list_agents():
    """列出所有可用的智能体"""
    categories = {
        "代码开发": ["code_master", "doc_generator", "code_reviewer"],
        "文件管理": ["file_manager", "file_converter", "file_search"],
        "数据处理": ["data_processor", "data_validator"],
        "文档处理": ["pdf_tools", "doc_converter"],
        "Web自动化": ["web_assistant"],
        "系统管理": ["system_monitor", "log_analyzer", "task_scheduler"],
        "通信": ["notification_center"],
        "图像处理": ["image_editor"],
        "版本控制": ["git_helper", "release_manager"],
        "测试": ["test_runner", "e2e_tester", "load_tester", "test_generator"],
        "AI/ML": ["ml_assistant", "ai_studio"],
        "安全": ["security_scanner", "audit_logger"],
        "DevOps": ["deploy_manager", "ci_builder"],
        "项目管理": ["project_tracker", "doc_assistant"],
        "文本处理": ["text_analyzer", "translator"],
        "数据库": ["db_manager", "data_seeder"],
        "其他": ["economy_news"],
    }

    print("\n" + "=" * 60)
    print("MindMate 精简智能体系统 (30个核心智能体)")
    print("=" * 60)

    total = 0
    for category, agents in categories.items():
        print(f"\n{category}:")
        for agent_id in agents:
            if agent_id in ALL_AGENTS:
                total += 1
                print(f"  - {agent_id}")

    print(f"\n总计: {total} 个智能体")
    print("=" * 60 + "\n")


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="MindMate - 精简智能体系统 (30个核心智能体)",
        epilog="""
使用示例:
  python main.py --list                          # 列出所有智能体
  python main.py --agent code_master --operation analyze --target ./src
  python main.py --agent file_manager --operation organize --target ./downloads
  python main.py --agent pdf_tools --operation merge --input file1.pdf file2.pdf --output merged.pdf
        """,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--agent",
        type=str,
        help="选择要运行的智能体"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="列出所有可用的智能体"
    )
    parser.add_argument(
        "--operation",
        type=str,
        help="智能体操作类型"
    )
    parser.add_argument(
        "--target",
        type=str,
        default="",
        help="目标路径或URL"
    )
    parser.add_argument(
        "--query",
        type=str,
        help="搜索查询或处理内容"
    )
    parser.add_argument(
        "--input",
        type=str,
        action="append",
        help="输入文件（可多次使用）"
    )
    parser.add_argument(
        "--output",
        type=str,
        help="输出文件或目录"
    )
    parser.add_argument(
        "-p", "--pages",
        type=int,
        default=settings.default_page_count,
        help=f"抓取页数 (默认: {settings.default_page_count})"
    )
    parser.add_argument(
        "--mode",
        type=str,
        help="操作模式"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="详细输出"
    )

    args = parser.parse_args()

    # 列出所有智能体
    if args.list:
        list_agents()
        return

    # 检查是否指定了智能体
    if not args.agent:
        parser.print_help()
        list_agents()
        return

    # 检查 API 配置
    if not settings.openai_api_key:
        print("警告: 未配置 OPENAI_API_KEY，某些功能可能不可用")

    # 获取智能体注册中心
    registry = get_registry()

    # 动态加载并运行智能体
    try:
        agent = load_agent(args.agent)
        registry.register_agent(agent)

        print(f"\n{'='*50}")
        print(f"运行智能体: {agent.name} ({agent.agent_id})")
        print(f"{'='*50}\n")

        # 准备执行参数
        if args.agent == "economy_news":
            # 经济新闻智能体使用旧版API
            result = await agent.run(page_count=args.pages, output_path=args.output)
        elif args.agent in ["code_reviewer", "test_generator", "file_search"]:
            # 实用智能体使用特定方法
            result = await agent.execute({
                "target_path": args.target or ".",
                "query": args.query or "",
                "search_type": args.mode or "content"
            })
        else:
            # 精简智能体使用统一的input_data格式
            input_data = {
                "target_path": args.target,
                "operation": args.operation,
                "query": args.query,
            }

            if args.input:
                input_data["input"] = args.input
            if args.output:
                input_data["output"] = args.output
            if args.mode:
                input_data["mode"] = args.mode

            # 添加options
            options = {}
            if args.mode:
                options["mode"] = args.mode
            input_data["options"] = options

            result = await agent.execute(input_data)

        # 显示结果
        print(f"\n{'='*50}")

        # 处理两种返回格式
        is_success = False
        if "status" in result:
            is_success = result.get("status") == "success"
        elif "success" in result:
            is_success = result.get("success") is True

        if is_success:
            print(f"执行成功!")
            if "message" in result:
                print(f"消息: {result['message']}")
            if "summary" in result:
                print(f"摘要: {result.get('summary', {})}")
            if "results" in result and result["results"]:
                print(f"结果: {len(result['results'])} 项")
            # 显示资源信息（针对system_monitor）
            if "resources" in result:
                res = result["resources"]
                print(f"\n系统资源:")
                if "cpu" in res:
                    print(f"  CPU: {res['cpu']['percent']}%")
                if "memory" in res:
                    print(f"  内存: {res['memory']['percent']}%")
                if "disk" in res:
                    print(f"  磁盘: {res['disk']['percent']}%")
        else:
            error_msg = result.get("error") or result.get("errors", ["未知错误"])[0] if result.get("errors") else "未知错误"
            print(f"执行失败: {error_msg}")
        print(f"{'='*50}\n")

        sys.exit(0 if is_success else 1)

    except ValueError as e:
        print(f"错误: {e}")
        print(f"\n可用的智能体:")
        list_agents()
        sys.exit(1)
    except Exception as e:
        print(f"执行智能体时出错: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
