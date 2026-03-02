import pytest
import asyncio
from agents.economy_news import EconomyNewsAgent, EconomyNewsState
from agents.core import get_registry, AgentStatus

@pytest.mark.asyncio
async def test_economy_news_agent_creation():
    """测试经济新闻智能体创建"""
    agent = EconomyNewsAgent()
    
    assert agent.agent_id == "economy_news"
    assert agent.name == "经济新闻智能体"
    assert agent.status == AgentStatus.IDLE


@pytest.mark.asyncio
async def test_economy_news_initial_state():
    """测试初始状态"""
    agent = EconomyNewsAgent()
    state = agent.get_initial_state()
    
    assert "page_count" in state
    assert "raw_news" in state
    assert "analyses" in state
    assert state["status"] == "running"
    assert state["current_page"] == 1


@pytest.mark.asyncio
async def test_economy_news_graph_build():
    """测试工作流图构建"""
    agent = EconomyNewsAgent()
    graph = agent.build_graph()
    
    assert graph is not None


@pytest.mark.asyncio
async def test_economy_news_registry():
    """测试智能体注册"""
    registry = get_registry()
    agent = EconomyNewsAgent()
    registry.register_agent(agent)
    
    retrieved = registry.get_agent("economy_news")
    assert retrieved is not None
    assert retrieved.agent_id == "economy_news"
    
    info = registry.get_registry_info()
    assert info["total_agents"] >= 1
