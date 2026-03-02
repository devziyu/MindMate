"""
Agent Registry - Central registry for all agents.

Manages agent registration, discovery, and lifecycle.
"""
from typing import Dict, List, Optional, Type
import logging
from datetime import datetime

from .base import BaseAgent, AgentType, AgentStatus

logger = logging.getLogger(__name__)


class AgentRegistry:
    """
    Central registry for managing all agents.

    Provides agent registration, discovery, and lifecycle management.
    """

    _instance: Optional["AgentRegistry"] = None
    _agents: Dict[str, BaseAgent] = {}

    def __new__(cls) -> "AgentRegistry":
        """Singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize the registry."""
        if not hasattr(self, "initialized"):
            self._agents: Dict[str, BaseAgent] = {}
            self._agent_classes: Dict[str, Type[BaseAgent]] = {}
            self.initialized = True
            logger.info("AgentRegistry initialized")

    def register_agent(self, agent: BaseAgent) -> None:
        """
        Register an agent instance.

        Args:
            agent: Agent instance to register

        Raises:
            ValueError: If agent_id already exists
        """
        if agent.agent_id in self._agents:
            raise ValueError(f"Agent with id '{agent.agent_id}' already registered")

        self._agents[agent.agent_id] = agent
        logger.info(f"Registered agent: {agent.agent_id} ({agent.name})")

    def register_agent_class(
        self,
        agent_id: str,
        agent_class: Type[BaseAgent]
    ) -> None:
        """
        Register an agent class for lazy instantiation.

        Args:
            agent_id: Unique identifier for the agent
            agent_class: Agent class to register
        """
        self._agent_classes[agent_id] = agent_class
        logger.info(f"Registered agent class: {agent_id}")

    def unregister_agent(self, agent_id: str) -> None:
        """
        Unregister an agent.

        Args:
            agent_id: ID of agent to unregister
        """
        if agent_id in self._agents:
            agent = self._agents.pop(agent_id)
            logger.info(f"Unregistered agent: {agent_id}")

        if agent_id in self._agent_classes:
            del self._agent_classes[agent_id]
            logger.info(f"Unregistered agent class: {agent_id}")

    def get_agent(self, agent_id: str) -> Optional[BaseAgent]:
        """
        Get an agent by ID.

        Args:
            agent_id: Agent identifier

        Returns:
            Agent instance or None if not found
        """
        return self._agents.get(agent_id)

    def get_or_create_agent(
        self,
        agent_id: str,
        **kwargs
    ) -> Optional[BaseAgent]:
        """
        Get an existing agent or create from registered class.

        Args:
            agent_id: Agent identifier
            **kwargs: Arguments to pass to agent constructor

        Returns:
            Agent instance or None if not found
        """
        # Check if instance exists
        if agent_id in self._agents:
            return self._agents[agent_id]

        # Try to create from class
        if agent_id in self._agent_classes:
            agent_class = self._agent_classes[agent_id]
            agent = agent_class(**kwargs)
            self.register_agent(agent)
            return agent

        return None

    def list_agents(
        self,
        agent_type: Optional[AgentType] = None,
        status: Optional[AgentStatus] = None
    ) -> List[Dict[str, any]]:
        """
        List all registered agents with optional filtering.

        Args:
            agent_type: Filter by agent type
            status: Filter by status

        Returns:
            List of agent information dictionaries
        """
        agents = []

        for agent in self._agents.values():
            if agent_type and agent.agent_type != agent_type:
                continue
            if status and agent.status != status:
                continue

            agents.append(agent.get_info())

        return agents

    def get_agents_by_type(self, agent_type: AgentType) -> List[BaseAgent]:
        """
        Get all agents of a specific type.

        Args:
            agent_type: Type of agents to retrieve

        Returns:
            List of agents of the specified type
        """
        return [
            agent for agent in self._agents.values()
            if agent.agent_type == agent_type
        ]

    def get_available_agents(self) -> List[BaseAgent]:
        """
        Get all agents that are available (not running).

        Returns:
            List of available agents
        """
        return [
            agent for agent in self._agents.values()
            if agent.status != AgentStatus.RUNNING
        ]

    def start_agent(
        self,
        agent_id: str,
        input_data: Dict[str, any],
        **kwargs
    ) -> Dict[str, any]:
        """
        Start an agent with input data.

        Args:
            agent_id: Agent to start
            input_data: Input data for the agent
            **kwargs: Additional arguments

        Returns:
            Execution result

        Raises:
            ValueError: If agent not found
        """
        agent = self.get_agent(agent_id)
        if not agent:
            raise ValueError(f"Agent '{agent_id}' not found")

        import asyncio
        return asyncio.run(agent.execute(input_data, **kwargs))

    def stop_agent(self, agent_id: str) -> bool:
        """
        Stop a running agent.

        Args:
            agent_id: Agent to stop

        Returns:
            True if stopped, False otherwise
        """
        agent = self.get_agent(agent_id)
        if agent and agent.status == AgentStatus.RUNNING:
            agent.reset()
            return True
        return False

    def get_registry_info(self) -> Dict[str, any]:
        """
        Get registry information.

        Returns:
            Registry statistics and info
        """
        type_counts = {}
        status_counts = {}

        for agent in self._agents.values():
            type_counts[agent.agent_type.value] = type_counts.get(agent.agent_type.value, 0) + 1
            status_counts[agent.status.value] = status_counts.get(agent.status.value, 0) + 1

        return {
            "total_agents": len(self._agents),
            "registered_classes": len(self._agent_classes),
            "agents_by_type": type_counts,
            "agents_by_status": status_counts,
            "available_agents": len(self.get_available_agents())
        }

    def shutdown(self) -> None:
        """
        Shutdown the registry and cleanup resources.

        Stops all running agents and clears the registry.
        """
        logger.info("Shutting down AgentRegistry")

        for agent_id, agent in self._agents.items():
            if agent.status == AgentStatus.RUNNING:
                logger.info(f"Stopping agent: {agent_id}")
                agent.reset()

        self._agents.clear()
        self._agent_classes.clear()

        logger.info("AgentRegistry shutdown complete")


# Global registry instance
registry = AgentRegistry()


def get_registry() -> AgentRegistry:
    """
    Get the global agent registry instance.

    Returns:
        Global AgentRegistry instance
    """
    return registry
