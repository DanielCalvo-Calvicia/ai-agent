from dataclasses import dataclass
from typing import Callable, List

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


# Used by: `ApplicationServices`, `create_app()`, `ProfileRuns`; the tests also use it.
# Path: composition_root/application_services.py, composition_root/create_app.py, scripts/run_profile.py
# Used for: The MCP side: the executor (the tools port), the servers it can use and the optional availability check.
@dataclass(frozen=True)
class McpAdapters:
    """The MCP side: the executor (the tools port), the servers it can use and the optional availability check. Servers that cannot be used are left out and logged by name
    and reason (never a URL); a profile that names one stays enabled and is simply not offered its tools."""
    tools: MCPToolExecutor
    usable: List[McpServer]
    availability_check: Callable[[], object]

    @property
    def server_names(self) -> List[str]:
        return [server.name.value for server in self.usable]

    @classmethod
    def build(cls, servers: List[McpServer], activity: ToolActivityPort, settings: SettingsPort, clock: ClockPort) -> "McpAdapters":
        quiet_client_libraries()          # again: the logging set-up may have reset their levels
        usable, problems = ReachableServers.split(servers)
        for name, reason in problems.items():
            logger.warning("MCP server left out", server_name=name, reason=reason)
        manager = MCPClientManager(usable)
        catalog = MCPToolCatalog(manager, clock.monotonic)
        check = McpAvailabilityCheck(catalog, [server.name.value for server in usable], settings)
        check.run()          # optional (AI_AGENT_CHECK_MCP_<NAME>=1): lists the tools of those servers now and on every /available; only logs
        return cls(
            MCPToolExecutor(manager, catalog, activity, settings, clock),
            usable,
            check.run,
        )
