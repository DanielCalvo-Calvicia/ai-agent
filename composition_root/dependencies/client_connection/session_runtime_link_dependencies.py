from client_connection.application.ports.outbound.configuration_admin_port import ConfigurationAdminPort
from client_connection.application.ports.outbound.dashboard_read_port import DashboardReadPort
from client_connection.application.ports.outbound.session_runtime_port import SessionRuntimePort
from client_connection.application.ports.outbound.trace_read_port import TraceReadPort
from client_connection.infrastructure.outbound.session_runtime_link.configuration_admin_adapter import ConfigurationAdminRuntimeAdapter
from session_runtime.infrastructure.inbound.client_link.routes.configuration_admin_adapter import ConfigurationAdminLinkAdapter
from client_connection.infrastructure.outbound.session_runtime_link.dashboard_adapter import DashboardRuntimeAdapter
from client_connection.infrastructure.outbound.session_runtime_link.session_runtime_adapter import SessionRuntimeAdapter
from client_connection.infrastructure.outbound.session_runtime_link.trace_adapter import TraceRuntimeAdapter
from session_runtime.infrastructure.inbound.client_link.routes.dashboard_adapter import DashboardLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.session_adapter import SessionLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.trace_adapter import TraceLinkAdapter


def new_session_runtime_port(door: SessionLinkAdapter) -> SessionRuntimePort:
    return SessionRuntimeAdapter(door)


def new_admin_port(door: ConfigurationAdminLinkAdapter) -> ConfigurationAdminPort:
    return ConfigurationAdminRuntimeAdapter(door)


def new_trace_read_port(door: TraceLinkAdapter) -> TraceReadPort:
    return TraceRuntimeAdapter(door)


def new_dashboard_read_port(door: DashboardLinkAdapter) -> DashboardReadPort:
    return DashboardRuntimeAdapter(door)
