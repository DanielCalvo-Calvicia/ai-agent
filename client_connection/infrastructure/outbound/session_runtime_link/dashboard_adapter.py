from typing import Optional

from client_connection.application.ports.outbound.dashboard_read_port import DashboardReadPort
from session_runtime.application.dtos.inbound.dashboard.dashboard_view_dto import DashboardViewDTO
from session_runtime.infrastructure.inbound.client_link.routes.dashboard_adapter import DashboardLinkAdapter


# Used by: `new_dashboard_read_port()`.
# Path: composition_root/dependencies/client_connection/session_runtime_link_dependencies.py
# Used for: The client's dashboard port, answered by the runtime's dashboard door.
class DashboardRuntimeAdapter(DashboardReadPort):
    """The client's dashboard port, answered by the runtime's dashboard door. It holds no logic."""

    _door: DashboardLinkAdapter

    def __init__(self, door: DashboardLinkAdapter) -> None:
        self._door = door

    def read_view(self, view: str, name: Optional[str]) -> DashboardViewDTO:
        return self._door.read_view(view, name)

    def preview_prompt(self, profile: str, step: str) -> DashboardViewDTO:
        return self._door.preview_prompt(profile, step)
