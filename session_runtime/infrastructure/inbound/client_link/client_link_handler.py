from dataclasses import dataclass
from typing import Optional

from session_runtime.infrastructure.inbound.client_link.routes.configuration_admin_adapter import ConfigurationAdminLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.dashboard_adapter import DashboardLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.session_adapter import SessionLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.trace_adapter import TraceLinkAdapter


# Used by: `client_link()`.
# Path: composition_root/containers/session_runtime/client_link_container.py
# Used for: Declares the doors of the session runtime the client calls: the session door, the admin door only when the admin routes are on, the trace door only
# when the traces are on and the dashboard door only when the dashboard is on ...
@dataclass(frozen=True)
class ClientLinkHandler:
    """Declares the doors of the session runtime the client calls: the session door, the admin door only when the admin routes are on, the trace door only when the traces are on and the dashboard door only when the dashboard is on (ADR-023). The doors are in `routes/` and hold no
    logic (the same job as `rest_handler.go` of `dynamics_microservice`)."""
    session: SessionLinkAdapter
    admin: Optional[ConfigurationAdminLinkAdapter] = None
    trace: Optional[TraceLinkAdapter] = None
    dashboard: Optional[DashboardLinkAdapter] = None
