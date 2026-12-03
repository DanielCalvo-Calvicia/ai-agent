from abc import ABC, abstractmethod
from typing import Optional

from session_runtime.application.dtos.inbound.dashboard.dashboard_view_dto import DashboardViewDTO


# Used by: `client_link()`, `DashboardContainer`, `new_dashboard_link()`, `new_dashboard_reader()`, `DashboardService`, `DashboardLinkAdapter`.
# Path: composition_root/containers/session_runtime/client_link_container.py, composition_root/containers/session_runtime/dashboard_container.py,
# composition_root/dependencies/session_runtime/client_link_dependencies.py, composition_root/dependencies/session_runtime/dashboard_dependencies.py,
# session_runtime/application/runtime/dashboard/dashboard_service.py, session_runtime/infrastructure/inbound/client_link/routes/dashboard_adapter.py
# Used for: What the client calls to read what the service is configured with and has running (the dashboard routes, only when the dashboard switch is on): one
# view by name (`sessions`, `profiles`, `flows`, `steps`, `models`, `prompts`, ...
class DashboardReaderPort(ABC):
    """What the client calls to read what the service is configured with and has running (the dashboard routes, only when the dashboard switch is on): one view by name
    (`sessions`, `profiles`, `flows`, `steps`, `models`, `prompts`, `schemas`, `mcp`, `configuration`, `usage`), optionally one entry of it, and the final system prompt of a step.
    Read-only."""

    @abstractmethod
    def read_view(self, view: str, name: Optional[str]) -> DashboardViewDTO:
        raise NotImplementedError

    @abstractmethod
    def preview_prompt(self, profile: str, step: str) -> DashboardViewDTO:
        raise NotImplementedError
