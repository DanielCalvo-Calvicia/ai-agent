from client_connection.application.ports.outbound.session_runtime_port import SessionRuntimePort
from client_connection.application.ports.outbound.configuration_admin_port import ConfigurationAdminPort
from composition_root.dependencies.client_connection.session_runtime_link_dependencies import new_admin_port, new_session_runtime_port
from session_runtime.infrastructure.inbound.client_link.routes.configuration_admin_adapter import ConfigurationAdminLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.session_adapter import SessionLinkAdapter


def session_runtime_port(door: SessionLinkAdapter) -> SessionRuntimePort:
    """The client's port to the session runtime, answered by the runtime's session door."""
    return new_session_runtime_port(door)


def admin_port(door: ConfigurationAdminLinkAdapter) -> ConfigurationAdminPort:
    """The client's admin port, answered by the runtime's admin door."""
    return new_admin_port(door)
