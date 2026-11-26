from typing import Callable, Dict, List, Optional

import anyio
from shared_logging import get_logger

from engine.application.dtos.outbound.tools import McpServer, ToolDefinition
from engine.infrastructure.outbound.mcp.connection.call_result import error_types
from engine.infrastructure.outbound.mcp.connection.client_manager import MCPClientManager
from engine.infrastructure.outbound.mcp.connection.mcp_limits import FAILED_LISTING_TTL_SECONDS, LIST_TIMEOUT_SECONDS

logger = get_logger(__name__)


# Used by: `MCPToolCatalog`.
# Path: engine/infrastructure/outbound/mcp/catalog/tool_catalog.py
# Used for: The listing of this server failed less than FAILED_LISTING_TTL_SECONDS ago: it is not tried again yet.
class ListingRecentlyFailed(Exception):
    """The listing of this server failed less than FAILED_LISTING_TTL_SECONDS ago: it is not tried again yet."""


# Used by: `new_mcp()`, `McpAvailabilityCheck`, `MCPToolExecutor`; the tests also use it.
# Path: composition_root/dependencies/engine/mcp_dependencies.py, engine/infrastructure/outbound/mcp/catalog/availability.py,
# engine/infrastructure/outbound/mcp/execution/tool_executor.py
# Used for: Knows which tools each MCP server offers and which server owns a tool.
class MCPToolCatalog:
    """
    Knows which tools each MCP server offers and which server owns a tool.
    A server file with `allowed_tools` offers only those tools; the rest are hidden (and logged as a warning). A tool the domain refuses (a blank name,
    parameters that are not an object) is skipped and counted, never shown (Q13-9 A). An unreachable server offers no tools.
    """

    client_manager: MCPClientManager
    _monotonic: Callable[[], float]
    _failed_until: Dict[str, float]
    _tools_by_server: Dict[str, List[ToolDefinition]]
    _server_of_tool: Dict[str, str]

    def __init__(self, client_manager: MCPClientManager, monotonic: Callable[[], float]) -> None:
        self.client_manager = client_manager
        self._monotonic = monotonic
        self._failed_until = {}
        self._tools_by_server = {}
        self._server_of_tool = {}

    # -- what the callers use --------------------------------------------------------------------------------------------

    def list_tools(self, server_name: str) -> List[ToolDefinition]:
        """Synchronous. Call it from a worker thread (anyio.run cannot start inside a running event loop)."""
        try:
            return anyio.run(self.list_tools_async, server_name)
        except ListingRecentlyFailed:
            return []
        except Exception as error:
            logger.warning(
                "Could not list MCP tools",
                server_name=server_name,
                error_type=error_types(error),
            )
            return []

    def refresh_tools(self, server_name: str) -> List[ToolDefinition]:
        """Forgets what is known about the server (tools and a recent failure) and lists it again, over the network. What the optional availability check uses."""
        self._failed_until.pop(server_name, None)
        for tool in self._tools_by_server.pop(server_name, []):
            self._server_of_tool.pop(tool.name.value, None)
        return self.list_tools(server_name)

    async def list_tools_async(self, server_name: str) -> List[ToolDefinition]:
        if server_name in self._tools_by_server:
            return self._tools_by_server[server_name]

        server = self.client_manager.servers.get(server_name)
        if server is None:
            raise ValueError(f"No configuration found for MCP server: {server_name}")
        if self._monotonic() < self._failed_until.get(server_name, 0):
            raise ListingRecentlyFailed(server_name)

        listed = await self._fetch(server_name)
        tools = self._definitions(server, listed)
        self._tools_by_server[server_name] = tools
        for tool in tools:
            self._server_of_tool[tool.name.value] = server_name
        return tools

    async def server_of(self, tool_name: str) -> Optional[str]:
        """The server that offers the tool, looking at every usable server if needed."""
        if tool_name in self._server_of_tool:
            return self._server_of_tool[tool_name]

        for server_name in self.client_manager.servers:
            try:
                await self.list_tools_async(server_name)
            except ListingRecentlyFailed:
                continue
            except Exception as error:
                logger.warning(
                    "Error scanning MCP server",
                    server_name=server_name,
                    error_type=error_types(error),
                )
                continue
            if tool_name in self._server_of_tool:
                return self._server_of_tool[tool_name]

        return None

    # -- the listing itself ----------------------------------------------------------------------------------------------

    async def _fetch(self, server_name: str) -> list:
        """The tools the server lists, as the MCP client gives them. A failure starts the quiet time of FAILED_LISTING_TTL_SECONDS."""
        try:
            with anyio.fail_after(LIST_TIMEOUT_SECONDS):
                async with self.client_manager.session_scope(server_name) as session:
                    response = await session.list_tools()
        except Exception:
            self._failed_until[server_name] = self._monotonic() + FAILED_LISTING_TTL_SECONDS
            raise
        self._failed_until.pop(server_name, None)
        return list(response.tools)

    @staticmethod
    def _definitions(server: McpServer, listed: list) -> List[ToolDefinition]:
        tools: List[ToolDefinition] = []
        refused = 0
        for tool in listed:
            if not server.allows_tool(tool.name):
                logger.warning(
                    "MCP tool is not in allowed_tools, hiding it",
                    server_name=server.name.value,
                    tool_name=tool.name,
                )
                continue
            try:
                tools.append(ToolDefinition.of(
                    tool.name,
                    tool.description or "",
                    tool.inputSchema or {"type": "object", "properties": {}},
                    _read_only(tool),
                ))
            except ValueError:     # InvalidValue: the domain refuses this tool
                refused += 1
        if refused:
            logger.warning(
                "MCP tools the domain refuses were skipped",
                server_name=server.name.value,
                count=refused,
            )
        return tools


def _read_only(tool) -> bool:
    """Whether the server marks the tool as read-only (`annotations.readOnlyHint` is true). The MCP specification calls annotations hints, so this is only as
    good as the server: ai-agent trusts the servers of its own `mcps/` files, and a tool with no hint is not read-only."""
    annotations = getattr(tool, "annotations", None)
    return getattr(annotations, "readOnlyHint", None) is True
