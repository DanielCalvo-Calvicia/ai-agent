from typing import Optional

from session_runtime.application.dtos.inbound.dashboard.dashboard_view_dto import DashboardViewDTO
from session_runtime.application.ports.inbound.dashboard_reader_port import DashboardReaderPort
from session_runtime.infrastructure.inbound.client_link.helpers.require_type import require_type


# Used by: `DashboardRuntimeAdapter`, `dashboard_read_port()`, `new_dashboard_read_port()`, `new_dashboard_link()`, `ClientLinkHandler`.
# Path: client_connection/infrastructure/outbound/session_runtime_link/dashboard_adapter.py,
# composition_root/containers/client_connection/session_runtime_link_container.py,
# composition_root/dependencies/client_connection/session_runtime_link_dependencies.py,
# composition_root/dependencies/session_runtime/client_link_dependencies.py, session_runtime/infrastructure/inbound/client_link/client_link_handler.py
# Used for: The door the client calls to read the dashboard views (only when the dashboard switch is on).
class DashboardLinkAdapter:
    """The door the client calls to read the dashboard views (only when the dashboard switch is on). It checks that the names are texts and passes the call to the port; it holds no
    logic."""

    _port: DashboardReaderPort

    def __init__(self, port: DashboardReaderPort) -> None:
        self._port = port

    def read_view(self, view: str, name: Optional[str]) -> DashboardViewDTO:
        require_type(view, str, "The name of a dashboard view is a text.")
        if name is not None:
            require_type(name, str, "The name of an entry of a dashboard view is a text.")
        return self._port.read_view(view, name)

    def preview_prompt(self, profile: str, step: str) -> DashboardViewDTO:
        require_type(profile, str, "The name of a profile is a text.")
        require_type(step, str, "The name of a step is a text.")
        return self._port.preview_prompt(profile, step)
