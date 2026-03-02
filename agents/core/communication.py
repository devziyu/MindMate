"""
Agent Communication Module

Handles inter-agent communication using message passing patterns.
"""
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import asyncio
import json
import logging

logger = logging.getLogger(__name__)


class MessageType(Enum):
    """Types of messages between agents."""
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    BROADCAST = "broadcast"
    ERROR = "error"


class MessagePriority(Enum):
    """Message priority levels."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4


@dataclass
class AgentMessage:
    """
    Message passed between agents.
    """
    message_id: str
    sender_id: str
    receiver_id: Optional[str]  # None for broadcast
    message_type: MessageType
    payload: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    priority: MessagePriority = MessagePriority.NORMAL
    correlation_id: Optional[str] = None
    reply_to: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary."""
        return {
            "message_id": self.message_id,
            "sender_id": self.sender_id,
            "receiver_id": self.receiver_id,
            "message_type": self.message_type.value,
            "payload": self.payload,
            "timestamp": self.timestamp.isoformat(),
            "priority": self.priority.value,
            "correlation_id": self.correlation_id,
            "reply_to": self.reply_to
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentMessage":
        """Create message from dictionary."""
        return cls(
            message_id=data["message_id"],
            sender_id=data["sender_id"],
            receiver_id=data.get("receiver_id"),
            message_type=MessageType(data["message_type"]),
            payload=data["payload"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            priority=MessagePriority(data.get("priority", 2)),
            correlation_id=data.get("correlation_id"),
            reply_to=data.get("reply_to")
        )


class MessageQueue:
    """
    In-memory message queue for agent communication.
    """

    def __init__(self, max_size: int = 1000):
        """
        Initialize the message queue.

        Args:
            max_size: Maximum queue size per agent
        """
        self._queues: Dict[str, asyncio.Queue] = {}
        self._max_size = max_size
        self._subscribers: Dict[str, List[str]] = {}
        self._lock = asyncio.Lock()

    async def send(self, message: AgentMessage) -> bool:
        """
        Send a message to the receiver.

        Args:
            message: Message to send

        Returns:
            True if sent successfully
        """
        if message.message_type == MessageType.BROADCAST:
            return await self._broadcast(message)

        receiver_id = message.receiver_id
        if not receiver_id:
            logger.warning("Message has no receiver_id")
            return False

        async with self._lock:
            if receiver_id not in self._queues:
                self._queues[receiver_id] = asyncio.Queue(maxsize=self._max_size)

            queue = self._queues[receiver_id]

        try:
            await asyncio.wait_for(queue.put(message), timeout=5.0)
            logger.debug(f"Message sent: {message.message_id} -> {receiver_id}")
            return True
        except asyncio.TimeoutError:
            logger.error(f"Queue full for {receiver_id}")
            return False

    async def _broadcast(self, message: AgentMessage) -> bool:
        """
        Broadcast a message to all subscribers.

        Args:
            message: Message to broadcast

        Returns:
            True if broadcast to at least one recipient
        """
        async with self._lock:
            subscribers = list(self._subscribers.get(message.sender_id, []))

        if not subscribers:
            logger.warning(f"No subscribers for {message.sender_id}")
            return False

        success_count = 0
        for subscriber_id in subscribers:
            broadcast_msg = AgentMessage(
                message_id=f"{message.message_id}_{subscriber_id}",
                sender_id=message.sender_id,
                receiver_id=subscriber_id,
                message_type=MessageType.NOTIFICATION,
                payload=message.payload,
                timestamp=message.timestamp,
                priority=message.priority
            )
            if await self.send(broadcast_msg):
                success_count += 1

        return success_count > 0

    async def receive(
        self,
        agent_id: str,
        timeout: Optional[float] = None
    ) -> Optional[AgentMessage]:
        """
        Receive a message for the agent.

        Args:
            agent_id: Agent ID to receive for
            timeout: Optional timeout in seconds

        Returns:
            Received message or None if timeout
        """
        async with self._lock:
            if agent_id not in self._queues:
                self._queues[agent_id] = asyncio.Queue(maxsize=self._max_size)

            queue = self._queues[agent_id]

        try:
            if timeout:
                message = await asyncio.wait_for(queue.get(), timeout=timeout)
            else:
                message = await queue.get()
            return message
        except asyncio.TimeoutError:
            return None

    async def subscribe(
        self,
        agent_id: str,
        publisher_id: str
    ) -> None:
        """
        Subscribe an agent to messages from a publisher.

        Args:
            agent_id: Agent that wants to subscribe
            publisher_id: Agent to subscribe to
        """
        async with self._lock:
            if publisher_id not in self._subscribers:
                self._subscribers[publisher_id] = []

            if agent_id not in self._subscribers[publisher_id]:
                self._subscribers[publisher_id].append(agent_id)
                logger.info(f"{agent_id} subscribed to {publisher_id}")

    async def unsubscribe(
        self,
        agent_id: str,
        publisher_id: str
    ) -> None:
        """
        Unsubscribe an agent from a publisher.

        Args:
            agent_id: Agent to unsubscribe
            publisher_id: Publisher agent ID
        """
        async with self._lock:
            if publisher_id in self._subscribers:
                if agent_id in self._subscribers[publisher_id]:
                    self._subscribers[publisher_id].remove(agent_id)
                    logger.info(f"{agent_id} unsubscribed from {publisher_id}")

    def get_queue_size(self, agent_id: str) -> int:
        """
        Get the current queue size for an agent.

        Args:
            agent_id: Agent ID

        Returns:
            Queue size
        """
        queue = self._queues.get(agent_id)
        return queue.qsize() if queue else 0


class MessageBus:
    """
    Central message bus for agent communication.
    """

    _instance: Optional["MessageBus"] = None

    def __new__(cls) -> "MessageBus":
        """Singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize the message bus."""
        if not hasattr(self, "initialized"):
            self._queue = MessageQueue()
            self._handlers: Dict[str, List[Callable]] = {}
            self.initialized = True
            logger.info("MessageBus initialized")

    async def send(
        self,
        sender_id: str,
        receiver_id: Optional[str],
        message_type: MessageType,
        payload: Dict[str, Any],
        priority: MessagePriority = MessagePriority.NORMAL,
        correlation_id: Optional[str] = None
    ) -> str:
        """
        Send a message through the bus.

        Args:
            sender_id: Sender agent ID
            receiver_id: Receiver agent ID (None for broadcast)
            message_type: Type of message
            payload: Message payload
            priority: Message priority
            correlation_id: Optional correlation ID for request/response

        Returns:
            Message ID
        """
        import uuid

        message = AgentMessage(
            message_id=str(uuid.uuid4()),
            sender_id=sender_id,
            receiver_id=receiver_id,
            message_type=message_type,
            payload=payload,
            priority=priority,
            correlation_id=correlation_id
        )

        await self._queue.send(message)
        return message.message_id

    async def receive(
        self,
        agent_id: str,
        timeout: Optional[float] = None
    ) -> Optional[AgentMessage]:
        """
        Receive a message for an agent.

        Args:
            agent_id: Agent ID
            timeout: Optional timeout

        Returns:
            Received message
        """
        return await self._queue.receive(agent_id, timeout)

    async def request(
        self,
        sender_id: str,
        receiver_id: str,
        payload: Dict[str, Any],
        timeout: float = 30.0
    ) -> Optional[Dict[str, Any]]:
        """
        Send a request and wait for response.

        Args:
            sender_id: Sender agent ID
            receiver_id: Receiver agent ID
            payload: Request payload
            timeout: Timeout in seconds

        Returns:
            Response payload or None
        """
        # Send request
        correlation_id = await self.send(
            sender_id=sender_id,
            receiver_id=receiver_id,
            message_type=MessageType.REQUEST,
            payload=payload,
            priority=MessagePriority.HIGH
        )

        # Wait for response
        start_time = asyncio.get_event_loop().time()
        while True:
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed >= timeout:
                logger.warning(f"Request timeout: {correlation_id}")
                return None

            remaining_timeout = timeout - elapsed
            message = await self.receive(sender_id, timeout=remaining_timeout)

            if message and message.correlation_id == correlation_id:
                if message.message_type == MessageType.RESPONSE:
                    return message.payload
                elif message.message_type == MessageType.ERROR:
                    logger.error(f"Request error: {message.payload}")
                    return None

    async def respond(
        self,
        sender_id: str,
        receiver_id: str,
        correlation_id: str,
        payload: Dict[str, Any],
        is_error: bool = False
    ) -> str:
        """
        Send a response to a request.

        Args:
            sender_id: Sender agent ID
            receiver_id: Original sender ID
            correlation_id: Correlation ID from request
            payload: Response payload
            is_error: Whether this is an error response

        Returns:
            Message ID
        """
        return await self.send(
            sender_id=sender_id,
            receiver_id=receiver_id,
            message_type=MessageType.ERROR if is_error else MessageType.RESPONSE,
            payload=payload,
            correlation_id=correlation_id
        )

    def register_handler(
        self,
        message_type: MessageType,
        handler: Callable
    ) -> None:
        """
        Register a message handler.

        Args:
            message_type: Type of message to handle
            handler: Handler function
        """
        if message_type.value not in self._handlers:
            self._handlers[message_type.value] = []
        self._handlers[message_type.value].append(handler)


# Global message bus instance
message_bus = MessageBus()


def get_message_bus() -> MessageBus:
    """Get the global message bus instance."""
    return message_bus
