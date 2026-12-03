from abc import ABC, abstractmethod
from typing import Optional

from session_runtime.application.dtos.inbound.dashboard.dashboard_view_dto import DashboardViewDTO


# Used by: `RestHandler`, `DashboardRoutes`, `DashboardRuntimeAdapter`, `http_app()`, `dashboard_read_port()`, `new_app()`, `new_dashboard_read_port()`.
# Path: client_connection/infrastructure/inbound/rest/rest_handler.py, client_connection/infrastructure/inbound/rest/routes/dashboard_routes.py,
# client_connection/infrastructure/outbound/session_runtime_link/dashboard_adapter.py, composition_root/containers/client_connection/http_container.py,
# composition_root/containers/client_connection/session_runtime_link_container.py, composition_root/dependencies/client_connection/routes_dependencies.py,
# composition_root/dependencies/client_connection/session_runtime_link_dependencies.py
# Used for: What the client (the dashboard routes) asks of the session runtime: one view by name, optionally one entry of it, and the final system prompt of a
# step.
class DashboardReadPort(ABC):
    """What the client (the dashboard routes) asks of the session runtime: one view by name, optionally one entry of it, and the final system prompt of a step. Read-only; only when
    the dashboard switch is on."""

    @abstractmethod
    def read_view(self, view: str, name: Optional[str]) -> DashboardViewDTO:
        raise NotImplementedError

    @abstractmethod
    def preview_prompt(self, profile: str, step: str) -> DashboardViewDTO:
        raise NotImplementedError
