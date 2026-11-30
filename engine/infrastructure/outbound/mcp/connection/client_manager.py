from contextlib import asynccontextmanager
from typing import Dict, List

from mcp import ClientSession
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamablehttp_client
from shared_logging import inject_headers

from engine.application.dtos.outbound.tools import McpServer
from engine.infrastructure.outbound.mcp.quiet_libraries import quiet_client_libraries

quiet_client_libraries()


# Used by: `new_mcp()`, `MCPToolCatalog`, `MCPToolExecutor`; the tests also use it.
# Path: composition_root/dependencies/engine/mcp_dependencies.py, engine/infrastructure/outbound/mcp/catalog/tool_catalog.py,
# engine/infrastructure/outbound/mcp/execution/tool_executor.py
# Used for: Opens a session to a configured MCP server: `sse` or `streamable_http`.
class MCPClientManager:
    """Opens a session to a configured MCP server: `sse` or `streamable_http`. It is given the servers that can be used (`ReachableServers`)."""

    servers: Dict[str, McpServer]

    def __init__(self, servers: List[McpServer]) -> None:
        self.servers = {server.name.value: server for server in servers}

    @asynccontextmanager
    async def session_scope(self, server_name: str):
        """Async context manager for a server session."""
        server = self.servers.get(server_name)
        if server is None:
            raise ValueError(f"No configuration found for MCP server: {server_name}")
        if not server.url:
            raise ValueError(f"MCP server '{server_name}' has no url configured")

        # propagate the trace context to the MCP server (W3C traceparent)
        headers = dict(inject_headers())

        async with self._streams(server.transport.value, server.url, headers) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                yield session

    @asynccontextmanager
    async def _streams(self, server_type: str, url: str, headers: Dict[str, str]):
        """The (read, write) streams of the transport of `server_type`."""
        if server_type == "streamable_http":
            # a third element (session id getter) is not needed: the server is stateless and each call opens its own session
            async with streamablehttp_client(
                url,
                headers=headers,
            ) as (
                read,
                write,
                _get_session_id,
            ):
                yield read, write
        elif server_type == "sse":
            async with sse_client(url, headers=headers) as (read, write):
                yield read, write
        else:
            raise ValueError(f"Unsupported MCP server type: {server_type}")
