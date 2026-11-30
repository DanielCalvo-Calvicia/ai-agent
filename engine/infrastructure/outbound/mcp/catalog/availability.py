"""The optional availability check of an MCP server.

AI_AGENT_CHECK_MCP_<NAME>=1 asks for a reachability check of the MCP server <NAME> (its name in upper case, anything that is not a letter or a digit as `_`): it
lists the tools of the server, over the network, and only LOGS the result. Unset or 0: nothing is checked. It never changes an answer.
"""

import re
from typing import Iterable, List

from shared_logging import get_logger

from engine.application.ports.outbound.settings_port import SettingsPort
from engine.infrastructure.outbound.mcp.catalog.tool_catalog import MCPToolCatalog

logger = get_logger(__name__)

CHECK_VARIABLE_PREFIX = "AI_AGENT_CHECK_MCP_"


def check_variable(server_name: str) -> str:
    """AI_AGENT_CHECK_MCP_DYNAMICS_MICROSERVICE for the server `dynamics_microservice`."""
    return CHECK_VARIABLE_PREFIX + re.sub(r"[^A-Za-z0-9]", "_", server_name).upper()


# Used by: `new_mcp()`; the tests also use it.
# Path: composition_root/dependencies/engine/mcp_dependencies.py
# Used for: the optional check (log only) that each configured MCP server can be reached.
class McpAvailabilityCheck:
    catalog: MCPToolCatalog
    server_names: List[str]
    _settings: SettingsPort

    def __init__(self, catalog: MCPToolCatalog, server_names: Iterable[str], settings: SettingsPort) -> None:
        self.catalog = catalog
        self.server_names = list(server_names)
        self._settings = settings

    def run(self) -> List[str]:
        """Checks the servers that asked for it. Logs a warning naming each one that is not reachable (or offers no tools; never a URL, an argument or an
        answer). Returns the names of those servers. Blocking: one listing of up to 10 s per checked server."""
        unreachable: List[str] = []
        for name in self.server_names:
            if (self._settings.get(check_variable(name)) or "").strip() != "1":
                continue
            tools = self.catalog.refresh_tools(name)
            if tools:
                # `not_read_only`: the tools their server does not mark as read-only, which the fast path (ADR-019) never runs (names only)
                logger.info(
                    "MCP server checked, it is reachable",
                    server_name=name,
                    tools=len(tools),
                    not_read_only=sorted(tool.name.value for tool in tools if not tool.read_only.value),
                )
            else:
                logger.warning("MCP server is not reachable or offers no tools", server_name=name)
                unreachable.append(name)
        return unreachable
