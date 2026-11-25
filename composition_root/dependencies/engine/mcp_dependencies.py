from typing import Callable, List, Tuple

from shared_logging import get_logger

from engine.application.dtos.outbound.tools import McpServer
from engine.application.ports.inbound.tool_activity_port import ToolActivityPort
from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.infrastructure.outbound.mcp.catalog.availability import McpAvailabilityCheck
from engine.infrastructure.outbound.mcp.catalog.tool_catalog import MCPToolCatalog
from engine.infrastructure.outbound.mcp.connection.client_manager import MCPClientManager
from engine.infrastructure.outbound.mcp.execution.tool_executor import MCPToolExecutor
from engine.infrastructure.outbound.mcp.quiet_libraries import quiet_client_libraries
from engine.infrastructure.outbound.mcp.reachable_servers import ReachableServers

logger = get_logger(__name__)


def new_mcp(
    servers: List[McpServer],
    activity: ToolActivityPort,
    settings: SettingsPort,
    clock: ClockPort,
) -> Tuple[MCPToolExecutor, List[McpServer], Callable[[], object]]:
    """The MCP client: the executor of the tools, the servers it can use and the availability check.

    Servers that cannot be used are left out and logged by name and reason (never a URL); a profile that names one stays enabled and is simply not offered its tools.
    """
    quiet_client_libraries()          # again: the logging set-up may have reset their levels
    usable, problems = ReachableServers.split(servers)
    for name, reason in problems.items():
        logger.warning("MCP server left out", server_name=name, reason=reason)
    manager = MCPClientManager(usable)
    catalog = MCPToolCatalog(manager, clock.monotonic)
    check = McpAvailabilityCheck(catalog, [server.name.value for server in usable], settings)
    check.run()          # optional (AI_AGENT_CHECK_MCP_<NAME>=1): lists the tools of those servers now and on every /available; only logs
    executor = MCPToolExecutor(manager, catalog, activity, settings, clock)
    return executor, usable, check.run
