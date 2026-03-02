from typing import Any, Dict, List, Optional, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import asyncio
import logging
import aiohttp
from urllib.parse import urljoin

logger = logging.getLogger(__name__)

class ServerStatus(Enum):
    UNKNOWN = "unknown"
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"

class LoadBalancingStrategy(Enum):
    ROUND_ROBIN = "round_robin"
    LEAST_CONNECTIONS = "least_connections"
    WEIGHTED = "weighted"

@dataclass
class MCPServerInfo:
    server_id: str
    name: str
    url: str
    description: Optional[str] = None
    status: ServerStatus = ServerStatus.UNKNOWN
    weight: int = 1
    max_connections: int = 100
    current_connections: int = 0
    supported_tools: Set[str] = field(default_factory=set)

    def is_available(self) -> bool:
        return self.status in (ServerStatus.HEALTHY, ServerStatus.DEGRADED) and self.current_connections < self.max_connections

    def increment_connections(self) -> None:
        self.current_connections += 1

    def decrement_connections(self) -> None:
        self.current_connections = max(0, self.current_connections - 1)

@dataclass
class MCPResponse:
    request_id: str
    server_id: str
    success: bool
    data: Any = None
    error: Optional[str] = None
    execution_time: float = 0.0

class LoadBalancer:
    def __init__(self):
        self._round_robin_index = 0
        self._lock = asyncio.Lock()

    async def select_server(self, servers: List[MCPServerInfo], tool_name: Optional[str] = None) -> Optional[MCPServerInfo]:
        if tool_name:
            servers = [s for s in servers if tool_name in s.supported_tools]
        servers = [s for s in servers if s.is_available()]
        if not servers:
            return None
        async with self._lock:
            server = servers[self._round_robin_index % len(servers)]
            self._round_robin_index += 1
            return server

class MCPRouter:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, "initialized"):
            self._servers = {}
            self._tool_mapping = {}
            self._load_balancer = LoadBalancer()
            self._http_session = None
            self._running = False
            self.initialized = True
            logger.info("MCPRouter initialized")

    async def start(self):
        if self._running:
            return
        self._running = True
        self._http_session = aiohttp.ClientSession()
        logger.info("MCPRouter started")

    async def stop(self):
        if not self._running:
            return
        self._running = False
        if self._http_session:
            await self._http_session.close()

    def register_server(self, server_id: str, name: str, url: str, supported_tools: Optional[List[str]] = None):
        server = MCPServerInfo(
            server_id=server_id, name=name, url=url,
            supported_tools=set(supported_tools or []),
            status=ServerStatus.HEALTHY
        )
        self._servers[server_id] = server
        for tool in server.supported_tools:
            if tool not in self._tool_mapping:
                self._tool_mapping[tool] = []
            self._tool_mapping[tool].append(server_id)
        logger.info(f"Registered MCP Server: {server_id}")

    async def route_request(self, tool_name: str, params: Dict[str, Any], timeout: float = 30.0) -> MCPResponse:
        import uuid, time
        request_id = str(uuid.uuid4())
        start_time = time.time()
        servers = list(self._servers.values())
        server = await self._load_balancer.select_server(servers, tool_name)
        if not server:
            raise ValueError(f"No available server for tool: {tool_name}")
        server.increment_connections()
        try:
            url = urljoin(server.url, f"/tools/{tool_name}")
            payload = {"request_id": request_id, "params": params}
            async with self._http_session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=timeout)) as response:
                execution_time = time.time() - start_time
                if response.status == 200:
                    data = await response.json()
                    return MCPResponse(request_id=request_id, server_id=server.server_id, success=True, data=data.get("result"), execution_time=execution_time)
                else:
                    return MCPResponse(request_id=request_id, server_id=server.server_id, success=False, error=await response.text(), execution_time=execution_time)
        finally:
            server.decrement_connections()

    def get_router_info(self) -> Dict[str, Any]:
        return {
            "total_servers": len(self._servers),
            "healthy_servers": sum(1 for s in self._servers.values() if s.status == ServerStatus.HEALTHY),
            "total_tools": len(self._tool_mapping),
            "running": self._running
        }

    def list_servers(self) -> List[Dict[str, Any]]:
        return [
            {
                "server_id": s.server_id,
                "name": s.name,
                "url": s.url,
                "status": s.status.value,
                "connections": s.current_connections,
                "supported_tools": list(s.supported_tools)
            }
            for s in self._servers.values()
        ]

router = MCPRouter()

def get_router():
    return router
