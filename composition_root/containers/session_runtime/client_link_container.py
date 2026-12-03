from typing import Optional

from composition_root.dependencies.session_runtime.client_link_dependencies import new_admin_link, new_dashboard_link, new_session_link, new_trace_link
from session_runtime.application.ports.inbound.configuration_admin_port import ConfigurationAdminPort
from session_runtime.application.ports.inbound.dashboard_reader_port import DashboardReaderPort
from session_runtime.application.ports.inbound.session_port import SessionInboundPort
from session_runtime.application.ports.inbound.trace_reader_port import TraceReaderPort
from session_runtime.infrastructure.inbound.client_link.client_link_handler import ClientLinkHandler


def client_link(
    service: SessionInboundPort,
    admin_service: Optional[ConfigurationAdminPort] = None,
    trace_reader: Optional[TraceReaderPort] = None,
    dashboard_reader: Optional[DashboardReaderPort] = None,
) -> ClientLinkHandler:
    """The doors of the session runtime the client calls: the session service behind the door that checks the call and passes it on, and the admin service behind its own door
    when there is one (the admin routes are on), the trace door when the traces are on, and the dashboard door when the dashboard is on."""
    admin = None
    if admin_service is not None:
        admin = new_admin_link(admin_service)
    trace = None
    if trace_reader is not None:
        trace = new_trace_link(trace_reader)
    dashboard = None
    if dashboard_reader is not None:
        dashboard = new_dashboard_link(dashboard_reader)
    return ClientLinkHandler(
        session=new_session_link(service),
        admin=admin,
        trace=trace,
        dashboard=dashboard,
    )
