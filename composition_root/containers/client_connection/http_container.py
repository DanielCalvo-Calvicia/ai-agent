from typing import Callable, Optional

from fastapi import FastAPI

from composition_root.dependencies.client_connection.routes_dependencies import new_app
from client_connection.application.ports.outbound.configuration_admin_port import ConfigurationAdminPort
from client_connection.application.ports.outbound.dashboard_read_port import DashboardReadPort
from client_connection.application.ports.outbound.session_runtime_port import SessionRuntimePort
from client_connection.application.ports.outbound.trace_read_port import TraceReadPort


def http_app(
    session_port: SessionRuntimePort,
    availability_check: Optional[Callable[[], object]] = None,
    admin_port: Optional[ConfigurationAdminPort] = None,
    admin_token: Optional[str] = None,
    docs_enabled: bool = False,
    trace_port: Optional[TraceReadPort] = None,
    dashboard_port: Optional[DashboardReadPort] = None,
) -> FastAPI:
    """The HTTP side of the service: the FastAPI application with its routes (`/session/*`, `/health`, `/available`) and the tracing middleware. The internal routes
    (`/admin/*`, `/docs`...) exist only when their switch is on (T-13.2)."""
    return new_app(
        session_port,
        availability_check,
        admin_port,
        admin_token,
        docs_enabled,
        trace_port,
        dashboard_port,
    )
