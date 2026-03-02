"""
实用智能体测试
"""
import pytest
import asyncio
import tempfile
from pathlib import Path

from agents.code_reviewer import CodeReviewerAgent
from agents.test_generator import TestGeneratorAgent
from agents.file_search import FileSearchAgent


@pytest.mark.asyncio
async def test_code_reviewer_creation():
    """测试代码审查智能体创建"""
    agent = CodeReviewerAgent()
    assert agent.agent_id == "code_reviewer"
    assert agent.name == "代码审查智能体"


@pytest.mark.asyncio
async def test_file_search():
    """测试文件搜索智能体"""
    agent = FileSearchAgent()

    # 创建临时测试文件
    with tempfile.TemporaryDirectory() as tmpdir:
        test_file = Path(tmpdir) / "test.py"
        test_file.write_text("def hello():\n    print('TODO: implement')\n    return True\n")

        result = await agent.search(
            target_path=tmpdir,
            query="TODO",
            search_type="content"
        )

        assert result["status"] == "success"
        # 验证找到了至少一个结果
        results = result.get("results", [])
        assert len(results) >= 1


@pytest.mark.asyncio
async def test_file_search_by_name():
    """测试按文件名搜索"""
    agent = FileSearchAgent()

    with tempfile.TemporaryDirectory() as tmpdir:
        test_file = Path(tmpdir) / "sample.py"
        test_file.write_text("def test(): pass\n")

        result = await agent.search(
            target_path=tmpdir,
            query="sample",
            search_type="name"
        )

        assert result["status"] == "success"


@pytest.mark.asyncio
async def test_test_generator_creation():
    """测试测试生成智能体创建"""
    agent = TestGeneratorAgent()
    assert agent.agent_id == "test_generator"


@pytest.mark.asyncio
async def test_code_review_basic_analysis():
    """测试代码审查的基础分析功能"""
    from agents.code_reviewer.agent import CodeReviewerAgent

    agent = CodeReviewerAgent()

    # 测试基础代码分析 - 移除注释以触发长行检测
    code = "Very long line that exceeds 100 characters and should be flagged as a style violation\ndef bad_function():\n    eval(user_input)\n    print('debug')\n    TODO: fix this\n    return None\n"

    issues = agent._basic_code_analysis(code)

    # 应该找到问题 (长行, eval, print, TODO)
    assert len(issues) >= 2


@pytest.mark.asyncio
async def test_agent_registry_with_practical_agents():
    """测试实用智能体注册"""
    from agents.core import get_registry

    registry = get_registry()

    # 注册代码审查智能体
    agent = CodeReviewerAgent()
    registry.register_agent(agent)

    # 验证注册成功
    agents = registry.list_agents()
    agent_ids = [a["agent_id"] for a in agents]
    assert "code_reviewer" in agent_ids
