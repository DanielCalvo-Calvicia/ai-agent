from abc import ABC, abstractmethod

from session_runtime.application.dtos.outbound.configuration.configuration_overview_dto import ConfigurationOverviewDTO


# Used by: `new_dashboard_reader()`, `DashboardService`, `ConfigurationOverviewLinkAdapter`.
# Path: composition_root/dependencies/session_runtime/dashboard_dependencies.py, session_runtime/application/runtime/dashboard/dashboard_service.py,
# session_runtime/infrastructure/outbound/engine_link/configuration_overview_adapter.py
# Used for: What the runtime asks the engine about the state of its configuration, for the dashboard: when it was loaded, which versions are kept and how many
# runs refer to each, why a profile is disabled and which MCP servers can be used ...
class ConfigurationOverviewPort(ABC):
    """What the runtime asks the engine about the state of its configuration, for the dashboard: when it was loaded, which versions are kept and how many runs refer to each, why a
    profile is disabled and which MCP servers can be used (host name only). Read-only."""

    @abstractmethod
    def overview(self) -> ConfigurationOverviewDTO:
        raise NotImplementedError
