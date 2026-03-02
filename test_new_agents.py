"""
测试新增的4个合并智能体（直接导入）
"""
import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

# 直接导入智能体类，避免通过__init__.py导入所有
from agents.text_analyzer.agent import TextAnalyzerAgent
from agents.translator.agent import TranslatorAgent
from agents.db_manager.agent import DatabaseManagerAgent
from agents.data_seeder.agent import DataSeederAgent


async def test_text_analyzer():
    """测试文本分析器"""
    print("\n" + "=" * 80)
    print("测试 TextAnalyzerAgent")
    print("=" * 80)

    agent = TextAnalyzerAgent()
    text = """
    人工智能技术正在快速发展。机器学习、深度学习和自然语言处理等领域
    取得了重大突破。这些技术正在改变我们的生活和工作方式。
    我觉得这真是太棒了！
    """

    # 测试摘要
    print("\n【测试摘要】")
    result = await agent.analyze("summarize", text)
    print(f"状态: {result.get('status')}")

    # 测试关键词
    print("\n【测试关键词提取】")
    result = await agent.analyze("keywords", text, {"top_k": 5})
    print(f"状态: {result.get('status')}")

    # 测试情感分析
    print("\n【测试情感分析】")
    result = await agent.analyze("sentiment", text)
    print(f"状态: {result.get('status')}")

    # 测试分类
    print("\n【测试文本分类】")
    result = await agent.analyze("classify", text)
    print(f"状态: {result.get('status')}")


async def test_translator():
    """测试翻译助手"""
    print("\n" + "=" * 80)
    print("测试 TranslatorAgent")
    print("=" * 80)

    agent = TranslatorAgent()
    text = "This is a test document for checking readability and translation quality."

    # 测试可读性评分
    print("\n【测试可读性评分】")
    result = await agent.process("readability", text)
    print(f"状态: {result.get('status')}")

    # 测试查重
    print("\n【测试查重检测】")
    result = await agent.process("plagiarism", text, {"threshold": 0.8})
    print(f"状态: {result.get('status')}")


async def test_db_manager():
    """测试数据库管理器"""
    print("\n" + "=" * 80)
    print("测试 DatabaseManagerAgent")
    print("=" * 80)

    agent = DatabaseManagerAgent()

    # 测试查询优化
    query = "SELECT * FROM users WHERE name LIKE '%test%' ORDER BY rand()"
    print("\n【测试查询优化】")
    result = await agent.manage("optimize", query=query)
    print(f"状态: {result.get('status')}")

    # 测试迁移管理
    print("\n【测试迁移管理】")
    migration_config = {
        "name": "add_user_age",
        "operations": [
            {"action": "add_column", "table": "users", "details": "ADD COLUMN age INT"},
            {"action": "create_index", "table": "users", "details": "email"}
        ]
    }
    result = await agent.manage("migration", migration_config=migration_config)
    print(f"状态: {result.get('status')}")

    # 测试备份
    print("\n【测试数据备份】")
    backup_config = {
        "name": "test_backup",
        "tables": ["users", "orders"]
    }
    result = await agent.manage("backup", backup_config=backup_config)
    print(f"状态: {result.get('status')}")


async def test_data_seeder():
    """测试数据种子器"""
    print("\n" + "=" * 80)
    print("测试 DataSeederAgent")
    print("=" * 80)

    agent = DataSeederAgent()

    # 测试生成测试数据
    print("\n【测试生成测试数据】")
    table_config = {
        "table_name": "users",
        "record_count": 5,
        "columns": [
            {"name": "id", "type": "int", "primary": True},
            {"name": "name", "type": "string"},
            {"name": "email", "type": "string"},
            {"name": "age", "type": "int"}
        ]
    }
    result = await agent.process("generate", table_config=table_config)
    print(f"状态: {result.get('status')}")

    # 测试结构比较
    print("\n【测试结构比较】")
    comparison_config = {
        "source_schema": {
            "users": {
                "columns": ["id", "name"],
                "types": ["INT", "VARCHAR(100)"]
            }
        },
        "target_schema": {
            "users": {
                "columns": ["id", "name", "email"],
                "types": ["INT", "VARCHAR(100)", "VARCHAR(255)"]
            }
        }
    }
    result = await agent.process("compare", comparison_config=comparison_config)
    print(f"状态: {result.get('status')}")


async def main():
    """运行所有测试"""
    print("\n" + "#" * 80)
    print("# 测试新增的4个合并智能体")
    print("#" * 80)

    try:
        await test_text_analyzer()
        await test_translator()
        await test_db_manager()
        await test_data_seeder()

        print("\n" + "=" * 80)
        print("所有测试完成!")
        print("=" * 80)

    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
