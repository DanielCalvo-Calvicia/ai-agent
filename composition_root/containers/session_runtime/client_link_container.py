from typing import Optional

from composition_root.dependencies.session_runtime.client_link_dependencies import new_admin_link, new_session_link
from session_runtime.application.ports.inbound.configuration_admin_port import ConfigurationAdminPort
from session_runtime.application.ports.inbound.session_port import SessionInboundPort
from session_runtime.infrastructure.inbound.client_link.client_link_handler import ClientLinkHandler


def client_link(service: SessionInboundPort, admin_service: Optional[ConfigurationAdminPort] = None) -> ClientLinkHandler:
    """The doors of the session runtime the client calls: the session service behind the door that checks the call and passes it on, and the admin service behind its own door
    when there is one (the admin routes are on)."""
    admin = None
    if admin_service is not None:
        admin = new_admin_link(admin_service)
    return ClientLinkHandler(
        session=new_session_link(service),
        admin=admin,
    )
