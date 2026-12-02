from client_connection.application.ports.outbound.session_runtime_port import SessionRuntimePort
from client_connection.application.ports.outbound.configuration_admin_port import ConfigurationAdminPort
from client_connection.application.ports.outbound.dashboard_read_port import DashboardReadPort
from client_connection.application.ports.outbound.trace_read_port import TraceReadPort
from composition_root.dependencies.client_connection.session_runtime_link_dependencies import new_admin_port, new_dashboard_read_port, new_session_runtime_port, new_trace_read_port
from session_runtime.infrastructure.inbound.client_link.routes.configuration_admin_adapter import ConfigurationAdminLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.dashboard_adapter import DashboardLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.session_adapter import SessionLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.trace_adapter import TraceLinkAdapter


def session_runtime_port(door: SessionLinkAdapter) -> SessionRuntimePort:
    """The client's port to the session runtime, answered by the runtime's session door."""
    return new_session_runtime_port(door)


def admin_port(door: ConfigurationAdminLinkAdapter) -> ConfigurationAdminPort:
    """The client's admin port, answered by the runtime's admin door."""
    return new_admin_port(door)


def trace_read_port(door: TraceLinkAdapter) -> TraceReadPort:
    """The client's trace port, answered by the runtime's trace door."""
    return new_trace_read_port(door)


def dashboard_read_port(door: DashboardLinkAdapter) -> DashboardReadPort:
    """The client's dashboard port, answered by the runtime's dashboard door."""
    return new_dashboard_read_port(door)
