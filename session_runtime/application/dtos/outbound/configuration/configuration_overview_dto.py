from dataclasses import dataclass
from typing import Tuple

from session_runtime.application.dtos.outbound.configuration.mcp_server_summary_dto import McpServerSummaryDTO


# Used by: `overview_of()`, `ConfigurationOverviewPort`, `DashboardService`, `mcp_view()`, `configuration_view()`, `ConfigurationOverviewLinkAdapter`.
# Path: session_runtime/application/mappers/outbound/configuration/configuration_overview_mapper.py,
# session_runtime/application/ports/outbound/configuration_overview_port.py, session_runtime/application/runtime/dashboard/dashboard_service.py,
# session_runtime/application/runtime/dashboard/helpers/mcp_views.py, session_runtime/application/runtime/dashboard/helpers/system_views.py,
# session_runtime/infrastructure/outbound/engine_link/configuration_overview_adapter.py
# Used for: The state of the configuration of the agent as the runtime holds it for the dashboard: the current version, when it was loaded, the files'
# fingerprint, the versions kept and how many runs and pauses refer to each, the profiles ...
@dataclass(frozen=True)
class ConfigurationOverviewDTO:
    """The state of the configuration of the agent as the runtime holds it for the dashboard: the current version, when it was loaded, the files' fingerprint, the versions kept and how
    many runs and pauses refer to each, the profiles that are disabled and why, how many problems the assembly found, and the MCP servers that can be used and those left out."""
    version: int
    loaded_at: str = ""
    fingerprint: str = ""
    kept_versions: Tuple[int, ...] = ()
    pinned: Tuple[Tuple[int, int], ...] = ()
    disabled_profiles: Tuple[Tuple[str, str], ...] = ()
    problems: int = 0
    mcp_servers: Tuple[McpServerSummaryDTO, ...] = ()
    mcp_errors: Tuple[str, ...] = ()
