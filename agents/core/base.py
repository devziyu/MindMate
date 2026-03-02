"""
Core Agent Framework - Base Agent

This module provides the base agent class that all agents inherit from.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Type, Callable
from enum import Enum
from datetime import datetime
import asyncio
import logging

from langgraph.graph import StateGraph, END
from langchain_core.runnables import RunnableConfig

from config.settings import settings

logger = logging.getLogger(__name__)


class AgentStatus(Enum):
    """Agent execution status."""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class AgentType(Enum):
    """Agent type classification."""
    NEWS_ANALYZER = "news_analyzer"
    KNOWLEDGE_CHAT = "knowledge_chat"
    DOCUMENT_PROCESSOR = "document_processor"
    CUSTOM = "custom"


class BaseAgent(ABC):
    """
    Abstract base class for all agents.

    All agents must inherit from this class and implement the required methods.
    """

    def __init__(
        self,
        agent_id: str,
        name: str,
        description: str,
        agent_type: AgentType,
        version: str = "1.0.0"
    ):
        """
        Initialize the base agent.

        Args:
            agent_id: Unique identifier for the agent
            name: Human-readable name
            description: What this agent does
            agent_type: Type classification
            version: Agent version
        """
        self.agent_id = agent_id
        self.name = name
        self.description = description
        self.agent_type = agent_type
        self.version = version
        self.status = AgentStatus.IDLE
        self.created_at = datetime.now()
        self._graph: Optional[StateGraph] = None
        self._state: Dict[str, Any] = {}
        self._callbacks: List[Callable] = []

    @abstractmethod
    def build_graph(self) -> StateGraph:
        """
        Build the LangGraph workflow for this agent.

        Returns:
            Compiled StateGraph ready for execution
        """
        pass

    @abstractmethod
    def get_initial_state(self) -> Dict[str, Any]:
        """
        Get the initial state for the agent workflow.

        Returns:
            Initial state dictionary
        """
        pass

    def register_callback(self, callback: Callable) -> None:
        """
        Register a callback function for agent events.

        Args:
            callback: Function to call on agent events
        """
        self._callbacks.append(callback)

    def _notify_callbacks(self, event: str, data: Dict[str, Any]) -> None:
        """Notify all registered callbacks of an event."""
        for callback in self._callbacks:
            try:
                callback(event, data)
            except Exception as e:
                logger.error(f"Callback error: {e}")

    async def execute(
        self,
        input_data: Dict[str, Any],
        config: Optional[RunnableConfig] = None
    ) -> Dict[str, Any]:
        """
        Execute the agent with the given input.

        Args:
            input_data: Input data for the agent
            config: Optional RunnableConfig

        Returns:
            Agent execution result
        """
        if self.status == AgentStatus.RUNNING:
            raise RuntimeError(f"Agent {self.agent_id} is already running")

        self.status = AgentStatus.RUNNING
        self._notify_callbacks("agent_started", {"agent_id": self.agent_id})

        try:
            # Build graph if not already built
            if self._graph is None:
                self._graph = self.build_graph()

            # Merge input with initial state
            state = {**self.get_initial_state(), **input_data}

            # Execute the workflow
            logger.info(f"Executing agent {self.agent_id}")
            result = await self._graph.ainvoke(state, config=config)

            self.status = AgentStatus.COMPLETED
            self._notify_callbacks("agent_completed", {
                "agent_id": self.agent_id,
                "result": result
            })

            return result

        except Exception as e:
            self.status = AgentStatus.FAILED
            self._notify_callbacks("agent_failed", {
                "agent_id": self.agent_id,
                "error": str(e)
            })
            logger.error(f"Agent {self.agent_id} failed: {e}")
            raise

    async def stream(
        self,
        input_data: Dict[str, Any],
        config: Optional[RunnableConfig] = None
    ):
        """
        Stream the agent execution with intermediate results.

        Args:
            input_data: Input data for the agent
            config: Optional RunnableConfig

        Yields:
            Intermediate states during execution
        """
        if self.status == AgentStatus.RUNNING:
            raise RuntimeError(f"Agent {self.agent_id} is already running")

        self.status = AgentStatus.RUNNING

        try:
            if self._graph is None:
                self._graph = self.build_graph()

            state = {**self.get_initial_state(), **input_data}

            async for event in self._graph.astream(state, config=config):
                yield event

            self.status = AgentStatus.COMPLETED

        except Exception as e:
            self.status = AgentStatus.FAILED
            logger.error(f"Agent {self.agent_id} failed: {e}")
            raise
        finally:
            if self.status != AgentStatus.RUNNING:
                self._notify_callbacks("agent_stream_ended", {
                    "agent_id": self.agent_id
                })

    def get_info(self) -> Dict[str, Any]:
        """
        Get agent information.

        Returns:
            Dictionary with agent metadata
        """
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "description": self.description,
            "type": self.agent_type.value,
            "version": self.version,
            "status": self.status.value,
            "created_at": self.created_at.isoformat()
        }

    def reset(self) -> None:
        """Reset agent state to idle."""
        self.status = AgentStatus.IDLE
        self._state = {}

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(id={self.agent_id}, name={self.name})>"


class WorkflowNode:
    """
    Decorator and wrapper for LangGraph workflow nodes.

    Provides consistent error handling and logging for all nodes.
    """

    def __init__(self, name: str):
        """
        Initialize the workflow node wrapper.

        Args:
            name: Node name for logging
        """
        self.name = name

    def __call__(self, func: Callable) -> Callable:
        """
        Wrap the function with error handling and logging.

        Args:
            func: The node function to wrap

        Returns:
            Wrapped function
        """
        async def wrapper(state: Dict[str, Any], config: Any = None) -> Dict[str, Any]:
            logger.info(f"Executing node: {self.name}")
            try:
                # Call the original function with or without config based on what it accepts
                import inspect
                sig = inspect.signature(func)
                if len(sig.parameters) >= 2:
                    result = await func(state, config)
                else:
                    result = await func(state)
                logger.info(f"Node {self.name} completed")
                return result
            except Exception as e:
                logger.error(f"Node {self.name} failed: {e}")
                raise

        return wrapper


def workflow_node(name: str) -> Callable:
    """
    Decorator factory for creating workflow nodes.

    Usage:
        @workflow_node("my_node")
        async def my_node_function(state: State) -> State:
            ...

    Args:
        name: Node name for logging

    Returns:
        Decorator function
    """
    return WorkflowNode(name)


class ConditionalEdge:
    """
    Conditional edge for LangGraph workflows.

    Provides a way to route between nodes based on state conditions.
    """

    def __init__(self, condition_func: Callable[[Dict[str, Any]], str]):
        """
        Initialize the conditional edge.

        Args:
            condition_func: Function that takes state and returns target node name
        """
        self.condition_func = condition_func

    def __call__(self, state: Dict[str, Any]) -> str:
        """Evaluate the condition and return target node."""
        return self.condition_func(state)


def conditional_edge(condition_func: Callable[[Dict[str, Any]], str]) -> ConditionalEdge:
    """
    Create a conditional edge for workflow routing.

    Usage:
        @conditional_edge
        def route_function(state: State) -> str:
            if state.get("error"):
                return "error_handler"
            return "next_node"

    Args:
        condition_func: Function that takes state and returns target node name

    Returns:
        ConditionalEdge instance
    """
    return ConditionalEdge(condition_func)
