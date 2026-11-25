from dataclasses import dataclass
from typing import Callable, List

from composition_root.dependencies.engine.mcp_dependencies import new_mcp
from engine.application.dtos.outbound.tools import McpServer
from engine.application.ports.inbound.tool_activity_port import ToolActivityPort
from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.infrastructure.outbound.mcp.execution.tool_executor import MCPToolExecutor


# Used by: `CapabilitiesContainer`, `session_runtime_link()`, `tools_link()`, `profile_runner()`, `session_service()`, `ProfileRuns`; the tests also use it.
# Path: composition_root/containers/engine/capabilities_container.py, composition_root/containers/engine/session_runtime_link_container.py,
# composition_root/containers/session_runtime/engine_link_container.py, composition_root/containers/session_runtime/services_container.py,
# scripts/run_profile.py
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
        executor, usable, availability_check = new_mcp(
            servers,
            activity,
            settings,
            clock,
        )
        return cls(
            executor,
            usable,
            availability_check,
        )
