"""
精简智能体测试脚本

测试 code_master 和 doc_generator 两个精简智能体的基本功能
"""
import asyncio
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from agents.code_master import CodeMasterAgent
from agents.doc_generator import DocGeneratorAgent


async def test_code_master():
    """测试 CodeMaster 智能体"""
    print("\n" + "="*60)
    print("测试 CodeMaster 智能体")
    print("="*60)

    agent = CodeMasterAgent()

    # 测试路径（使用项目自己的代码）
    test_path = str(project_root / "agents" / "code_master")

    # 测试 1: 分析操作
    print("\n[测试 1] 代码分析...")
    try:
        result = await agent.analyze(test_path)
        print(f"✓ 分析完成")
        print(f"  - 文件数: {result['summary'].get('total_files', 0)}")
        print(f"  - 分析结果: {result['summary'].get('analyze_results', 0)}")
    except Exception as e:
        print(f"✗ 分析失败: {e}")

    # 测试 2: 重构操作
    print("\n[测试 2] 重构分析...")
    try:
        result = await agent.refactor(test_path)
        print(f"✓ 重构分析完成")
        print(f"  - 重构机会: {result['summary'].get('refactor_opportunities', 0)}")
    except Exception as e:
        print(f"✗ 重构分析失败: {e}")

    # 测试 3: 格式化操作
    print("\n[测试 3] 代码格式化...")
    try:
        result = await agent.format(test_path, write=False)
        print(f"✓ 格式化完成")
        print(f"  - 格式问题: {result['summary'].get('format_issues', 0)}")
    except Exception as e:
        print(f"✗ 格式化失败: {e}")

    # 测试 4: 搜索操作
    print("\n[测试 4] 代码搜索...")
    try:
        result = await agent.search(test_path, "BaseAgent")
        print(f"✓ 搜索完成")
        print(f"  - 匹配数: {result['summary'].get('search_matches', 0)}")
    except Exception as e:
        print(f"✗ 搜索失败: {e}")

    print("\nCodeMaster 测试完成！")


async def test_doc_generator():
    """测试 DocGenerator 智能体"""
    print("\n" + "="*60)
    print("测试 DocGenerator 智能体")
    print("="*60)

    agent = DocGeneratorAgent()

    # 测试路径
    test_path = str(project_root / "agents" / "code_master")

    # 测试 1: API文档生成
    print("\n[测试 1] API 文档生成...")
    try:
        result = await agent.generate_api(test_path, write=False)
        print(f"✓ API文档生成完成")
        print(f"  - 状态: {result.get('status', 'unknown')}")
    except Exception as e:
        print(f"✗ API文档生成失败: {e}")

    # 测试 2: README生成
    print("\n[测试 2] README 生成...")
    try:
        result = await agent.generate_readme(test_path, write=False)
        print(f"✓ README生成完成")
        print(f"  - 状态: {result.get('status', 'unknown')}")
    except Exception as e:
        print(f"✗ README生成失败: {e}")

    # 测试 3: 架构文档生成
    print("\n[测试 3] 架构文档生成...")
    try:
        result = await agent.generate_architecture(test_path, write=False)
        print(f"✓ 架构文档生成完成")
        print(f"  - 状态: {result.get('status', 'unknown')}")
    except Exception as e:
        print(f"✗ 架构文档生成失败: {e}")

    # 测试 4: 注释生成
    print("\n[测试 4] 代码注释生成...")
    try:
        result = await agent.generate_comments(test_path, write=False)
        print(f"✓ 注释生成完成")
        print(f"  - 状态: {result.get('status', 'unknown')}")
    except Exception as e:
        print(f"✗ 注释生成失败: {e}")

    print("\nDocGenerator 测试完成！")


async def test_agent_info():
    """测试智能体信息"""
    print("\n" + "="*60)
    print("智能体信息")
    print("="*60)

    code_master = CodeMasterAgent()
    doc_generator = DocGeneratorAgent()

    print("\n[CodeMaster]")
    print(f"  ID: {code_master.agent_id}")
    print(f"  Name: {code_master.name}")
    print(f"  Description: {code_master.description}")
    print(f"  Type: {code_master.agent_type.value}")
    print(f"  Version: {code_master.version}")

    print("\n[DocGenerator]")
    print(f"  ID: {doc_generator.agent_id}")
    print(f"  Name: {doc_generator.name}")
    print(f"  Description: {doc_generator.description}")
    print(f"  Type: {doc_generator.agent_type.value}")
    print(f"  Version: {doc_generator.version}")


async def main():
    """主测试函数"""
    print("\n" + "="*60)
    print("精简智能体功能测试")
    print("="*60)
    print(f"项目路径: {project_root}")

    # 测试智能体信息
    await test_agent_info()

    # 测试 CodeMaster
    await test_code_master()

    # 测试 DocGenerator
    await test_doc_generator()

    print("\n" + "="*60)
    print("所有测试完成！")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())
