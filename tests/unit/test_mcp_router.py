import pytest
import asyncio
from mcp.router import MCPRouter, get_router, ServerStatus, MCPResponse

@pytest.mark.asyncio
async def test_router_initialization():
    router = MCPRouter()
    assert router is not None
    info = router.get_router_info()
    assert info["total_servers"] == 0

@pytest.mark.asyncio
async def test_register_server():
    router = MCPRouter()
    router.register_server(
        server_id="test_server",
        name="Test Server",
        url="http://localhost:8001",
        supported_tools=["test_tool"]
    )
    servers = router.list_servers()
    assert len(servers) == 1
    assert servers[0]["server_id"] == "test_server"
