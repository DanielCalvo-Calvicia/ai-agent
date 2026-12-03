from dataclasses import dataclass
from typing import Any


# Used by: `DashboardReadPort`, `DashboardRoutes`, `DashboardRuntimeAdapter`, `DashboardReaderPort`, `DashboardService`, `DashboardLinkAdapter`.
# Path: client_connection/application/ports/outbound/dashboard_read_port.py, client_connection/infrastructure/inbound/rest/routes/dashboard_routes.py,
# client_connection/infrastructure/outbound/session_runtime_link/dashboard_adapter.py, session_runtime/application/ports/inbound/dashboard_reader_port.py,
# session_runtime/application/runtime/dashboard/dashboard_service.py, session_runtime/infrastructure/inbound/client_link/routes/dashboard_adapter.py
# Used for: One view of the dashboard: its name, whether it exists (`found`: false for a view or an entry that is not there, with the reason in `message`) and
# its content as plain JSON-ready data.
@dataclass(frozen=True)
class DashboardViewDTO:
    """One view of the dashboard: its name, whether it exists (`found`: false for a view or an entry that is not there, with the reason in `message`) and its content as plain
    JSON-ready data."""
    view: str
    found: bool
    content: Any = None
    message: str = ""
