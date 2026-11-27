from dataclasses import dataclass
from typing import Optional

from session_runtime.infrastructure.inbound.client_link.routes.configuration_admin_adapter import ConfigurationAdminLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.session_adapter import SessionLinkAdapter


# Used by: `client_link()`.
# Path: composition_root/containers/session_runtime/client_link_container.py
# Used for: Declares the doors of the session runtime the client calls: the session door, and the admin door only when the admin routes are on.
@dataclass(frozen=True)
class ClientLinkHandler:
    """Declares the doors of the session runtime the client calls: the session door, and the admin door only when the admin routes are on. The doors are in `routes/` and hold no
    logic (the same job as `rest_handler.go` of `dynamics_microservice`)."""
    session: SessionLinkAdapter
    admin: Optional[ConfigurationAdminLinkAdapter] = None
