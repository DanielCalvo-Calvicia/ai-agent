from composition_root.dependencies.session_runtime.client_link_dependencies import new_admin_link, new_session_link
from session_runtime.application.ports.inbound.configuration_admin_port import ConfigurationAdminPort
from session_runtime.infrastructure.inbound.client_link.configuration_admin_adapter import ConfigurationAdminLinkAdapter
from session_runtime.application.ports.inbound.session_port import SessionInboundPort
from session_runtime.infrastructure.inbound.client_link.session_adapter import SessionLinkAdapter


def client_link(service: SessionInboundPort) -> SessionLinkAdapter:
    """The door of the session runtime the client calls: the session service behind the adapter that checks the call and passes it on."""
    return new_session_link(service)


def admin_link(service: ConfigurationAdminPort) -> ConfigurationAdminLinkAdapter:
    """The admin door of the session runtime the client calls: the admin service behind the adapter that checks the call and passes it on."""
    return new_admin_link(service)
