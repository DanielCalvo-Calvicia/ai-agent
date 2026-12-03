from session_runtime.application.ports.inbound.configuration_admin_port import ConfigurationAdminPort
from session_runtime.application.ports.inbound.dashboard_reader_port import DashboardReaderPort
from session_runtime.application.ports.inbound.session_port import SessionInboundPort
from session_runtime.application.ports.inbound.trace_reader_port import TraceReaderPort
from session_runtime.infrastructure.inbound.client_link.routes.configuration_admin_adapter import ConfigurationAdminLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.dashboard_adapter import DashboardLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.session_adapter import SessionLinkAdapter
from session_runtime.infrastructure.inbound.client_link.routes.trace_adapter import TraceLinkAdapter


def new_session_link(service: SessionInboundPort) -> SessionLinkAdapter:
    return SessionLinkAdapter(service)


def new_admin_link(service: ConfigurationAdminPort) -> ConfigurationAdminLinkAdapter:
    return ConfigurationAdminLinkAdapter(service)


def new_trace_link(reader: TraceReaderPort) -> TraceLinkAdapter:
    return TraceLinkAdapter(reader)


def new_dashboard_link(reader: DashboardReaderPort) -> DashboardLinkAdapter:
    return DashboardLinkAdapter(reader)
