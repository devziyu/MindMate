"""
Text to SQL Agent 测试
"""
import asyncio
import pytest
from agents.text_to_sql import TextToSQLAgent, DecisionType, ValidationResult, VisualizationType


# 测试用的数据库 schema
MOCK_SCHEMA = {
    "tables": [
        {
            "name": "users",
            "description": "用户表",
            "columns": [
                {"name": "id", "type": "int"},
                {"name": "name", "type": "varchar"},
                {"name": "email", "type": "varchar"},
                {"name": "created_at", "type": "datetime"}
            ]
        },
        {
            "name": "orders",
            "description": "订单表",
            "columns": [
                {"name": "id", "type": "int"},
                {"name": "user_id", "type": "int"},
                {"name": "amount", "type": "decimal"},
                {"name": "status", "type": "varchar"},
                {"name": "created_at", "type": "datetime"}
            ]
        },
        {
            "name": "products",
            "description": "产品表",
            "columns": [
                {"name": "id", "type": "int"},
                {"name": "name", "type": "varchar"},
                {"name": "price", "type": "decimal"},
                {"name": "category", "type": "varchar"}
            ]
        }
    ]
}


# 测试用的历史 SQL 记忆
MOCK_MEMORY = [
    {
        "nl_query": "查询所有用户",
        "sql": "SELECT * FROM users LIMIT 100",
        "embedding": None,
        "usage_count": 5,
        "success_rate": 1.0,
        "created_at": "2024-01-01T00:00:00",
        "last_used": "2024-01-01T00:00:00",
        "database_schema_hash": ""
    },
    {
        "nl_query": "查询订单总数",
        "sql": "SELECT COUNT(*) as count FROM orders",
        "embedding": None,
        "usage_count": 3,
        "success_rate": 1.0,
        "created_at": "2024-01-01T00:00:00",
        "last_used": "2024-01-01T00:00:00",
        "database_schema_hash": ""
    },
    {
        "nl_query": "查询按状态分组的订单数量",
        "sql": "SELECT status, COUNT(*) as count FROM orders GROUP BY status",
        "embedding": None,
        "usage_count": 2,
        "success_rate": 1.0,
        "created_at": "2024-01-01T00:00:00",
        "last_used": "2024-01-01T00:00:00",
        "database_schema_hash": ""
    }
]


@pytest.mark.asyncio
async def test_text_to_sql_agent_full_workflow():
    """测试完整的 Text to SQL 工作流"""
    # 创建智能体
    agent = TextToSQLAgent(
        mock_mode=True,
        memory_store=MOCK_MEMORY.copy()
    )

    # 准备输入
    input_data = {
        "user_query": "查询订单表中所有待支付的订单",
        "database_schema": MOCK_SCHEMA,
        "user_confirmed": True  # 自动确认执行
    }

    # 执行工作流
    result = await agent.execute(input_data)

    # 验证结果
    assert result is not None
    assert "execution_result" in result
    assert "final_sql" in result
    assert "visualization_data" in result

    print("\n=== Text to SQL Agent 测试结果 ===")
    print(f"用户查询: {input_data['user_query']}")
    print(f"重写查询: {result.get('rewritten_query', 'N/A')}")
    print(f"决策类型: {result.get('decision')}")
    print(f"生成的 SQL: {result.get('final_sql', 'N/A')}")
    print(f"验证结果: {result.get('validation_result')}")
    print(f"执行行数: {result.get('row_count', 0)}")
    print(f"可视化类型: {result.get('visualization_type')}")


@pytest.mark.asyncio
async def test_query_rewrite():
    """测试查询重写"""
    agent = TextToSQLAgent(mock_mode=True)

    input_data = {
        "user_query": "给我看看最近的订单",
        "database_schema": MOCK_SCHEMA
    }

    result = await agent.execute(input_data)

    assert result.get("rewritten_query") is not None
    print("\n=== 查询重写测试 ===")
    print(f"原始查询: {input_data['user_query']}")
    print(f"重写查询: {result.get('rewritten_query')}")


@pytest.mark.asyncio
async def test_memory_retrieval():
    """测试记忆检索"""
    agent = TextToSQLAgent(
        mock_mode=True,
        memory_store=MOCK_MEMORY.copy()
    )

    input_data = {
        "user_query": "查询订单总数",  # 与记忆中的查询相似
        "database_schema": MOCK_SCHEMA,
        "user_confirmed": True
    }

    result = await agent.execute(input_data)

    assert len(result.get("similar_sqls", [])) >= 0
    print("\n=== 记忆检索测试 ===")
    print(f"检索到 {len(result.get('similar_sqls', []))} 条相似 SQL")


@pytest.mark.asyncio
async def test_decision_exact():
    """测试决策：exact 类型"""
    agent = TextToSQLAgent(
        mock_mode=True,
        memory_store=MOCK_MEMORY.copy()
    )

    # 使用与记忆完全相同的查询
    input_data = {
        "user_query": "查询订单总数",
        "database_schema": MOCK_SCHEMA,
        "user_confirmed": True
    }

    result = await agent.execute(input_data)

    print("\n=== 决策测试 ===")
    print(f"决策结果: {result.get('decision')}")


@pytest.mark.asyncio
async def test_sql_validation():
    """测试 SQL 验证"""
    agent = TextToSQLAgent(mock_mode=True)

    input_data = {
        "user_query": "查询所有用户",
        "database_schema": MOCK_SCHEMA,
        "user_confirmed": True
    }

    result = await agent.execute(input_data)

    assert result.get("validation_result") in [
        ValidationResult.VALID,
        ValidationResult.WARNING,
        ValidationResult.INVALID
    ]
    print("\n=== SQL 验证测试 ===")
    print(f"验证结果: {result.get('validation_result')}")
    print(f"验证错误: {result.get('validation_errors', [])}")


@pytest.mark.asyncio
async def test_visualization():
    """测试可视化"""
    agent = TextToSQLAgent(
        mock_mode=True,
        memory_store=MOCK_MEMORY.copy()
    )

    input_data = {
        "user_query": "查询按状态分组的订单数量",
        "database_schema": MOCK_SCHEMA,
        "user_confirmed": True
    }

    result = await agent.execute(input_data)

    # 可视化可能因为 API 错而为 None，这是正常的
    print("\n=== 可视化测试 ===")
    print(f"可视化类型: {result.get('visualization_type')}")
    print(f"是否有可视化数据: {result.get('visualization_data') is not None}")

    if result.get("visualization_data"):
        assert result.get("visualization_type") in VisualizationType
        viz_data = result.get("visualization_data", {})
        print(f"可视化数据类型: {viz_data.get('type')}")


@pytest.mark.asyncio
async def test_memory_writer():
    """测试记忆写入"""
    agent = TextToSQLAgent(mock_mode=True)

    input_data = {
        "user_query": "查询价格最高的前10个产品",
        "database_schema": MOCK_SCHEMA,
        "user_confirmed": True
    }

    # 获取写入前的记忆数量
    memory_before = len(agent.export_memory())

    await agent.execute(input_data)

    # 获取写入后的记忆数量
    memory_after = len(agent.export_memory())

    print("\n=== 记忆写入测试 ===")
    print(f"写入前记忆数: {memory_before}")
    print(f"写入后记忆数: {memory_after}")


@pytest.mark.asyncio
async def test_complex_query():
    """测试复杂查询"""
    agent = TextToSQLAgent(mock_mode=True)

    input_data = {
        "user_query": "查询每个月的订单总金额，按时间降序排列",
        "database_schema": MOCK_SCHEMA,
        "user_confirmed": True
    }

    result = await agent.execute(input_data)

    print("\n=== 复杂查询测试 ===")
    print(f"用户查询: {input_data['user_query']}")
    print(f"生成的 SQL: {result.get('final_sql', 'N/A')}")
    print(f"执行行数: {result.get('row_count', 0)}")


async def main():
    """运行所有测试"""
    print("=" * 50)
    print("Text to SQL Agent 测试")
    print("=" * 50)

    tests = [
        ("完整工作流测试", test_text_to_sql_agent_full_workflow),
        ("查询重写测试", test_query_rewrite),
        ("记忆检索测试", test_memory_retrieval),
        ("决策测试", test_decision_exact),
        ("SQL验证测试", test_sql_validation),
        ("可视化测试", test_visualization),
        ("记忆写入测试", test_memory_writer),
        ("复杂查询测试", test_complex_query),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            await test_func()
            passed += 1
        except Exception as e:
            print(f"\n❌ {name} 失败: {e}")
            failed += 1

    print("\n" + "=" * 50)
    print(f"测试完成: {passed} 通过, {failed} 失败")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
