from session_runtime.application.ports.inbound.configuration_admin_port import ConfigurationAdminPort
from session_runtime.application.ports.inbound.session_port import SessionInboundPort
from session_runtime.infrastructure.inbound.client_link.routes.configuration_admin_adapter import ConfigurationAdminLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.session_adapter import SessionLinkAdapter


def new_session_link(service: SessionInboundPort) -> SessionLinkAdapter:
    return SessionLinkAdapter(service)


def new_admin_link(service: ConfigurationAdminPort) -> ConfigurationAdminLinkAdapter:
    return ConfigurationAdminLinkAdapter(service)
