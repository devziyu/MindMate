import pytest
import asyncio
from agents.core import BaseAgent, AgentType, AgentRegistry, get_registry, AgentStatus
from langgraph.graph import StateGraph, END
from typing import Dict, Any, TypedDict

class MockAgentState(TypedDict):
    input: str
    output: str
    step: int

class MockAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="test_agent",
            name="Test Agent",
            description="A test agent",
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        graph = StateGraph(MockAgentState)
        
        async def process_node(state: MockAgentState) -> MockAgentState:
            state["output"] = f"Processed: {state['input']}"
            state["step"] = state.get("step", 0) + 1
            return state
        
        graph.add_node("process", process_node)
        graph.set_entry_point("process")
        graph.add_edge("process", END)
        return graph.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {"input": "", "output": "", "step": 0}

@pytest.mark.asyncio
async def test_agent_execution():
    agent = MockAgent()
    result = await agent.execute({"input": "test"})
    assert result["output"] == "Processed: test"
    assert result["step"] == 1
    assert agent.status == AgentStatus.COMPLETED

@pytest.mark.asyncio
async def test_agent_registry():
    registry = get_registry()
    agent = MockAgent()
    registry.register_agent(agent)
    
    retrieved = registry.get_agent("test_agent")
    assert retrieved is not None
    assert retrieved.agent_id == "test_agent"
    
    info = registry.get_registry_info()
    assert info["total_agents"] >= 1
