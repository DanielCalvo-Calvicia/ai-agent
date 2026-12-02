from typing import Callable, Optional

from fastapi import FastAPI

from client_connection.application.ports.outbound.configuration_admin_port import ConfigurationAdminPort
from client_connection.application.ports.outbound.dashboard_read_port import DashboardReadPort
from client_connection.application.ports.outbound.session_runtime_port import SessionRuntimePort
from client_connection.application.ports.outbound.trace_read_port import TraceReadPort
from client_connection.infrastructure.inbound.rest.routes.admin_routes import AdminRoutes
from client_connection.infrastructure.inbound.rest.routes.dashboard_routes import DashboardRoutes
from client_connection.infrastructure.inbound.rest.routes.health_routes import HealthRoutes
from client_connection.infrastructure.inbound.rest.routes.session_routes import SessionRoutes
from client_connection.infrastructure.inbound.rest.routes.trace_routes import TraceRoutes


# Used by: `new_app()`.
# Path: composition_root/dependencies/client_connection/routes_dependencies.py
# Used for: Declares which REST endpoints the service exposes and wires each one to its route class in `routes/`; it holds no request-handling logic of its own
# (the same job as `rest_handler.go` of `dynamics_microservice`).
class RestHandler:
    """Declares which REST endpoints the service exposes and wires each one to its route class in `routes/`; it holds no request-handling logic of its own (the same job as
    `rest_handler.go` of `dynamics_microservice`). The admin routes are registered ONLY when an admin port and a token are given, the trace routes ONLY when a trace port and a token are given, and the dashboard routes ONLY when a dashboard port and a token are given: without them they do not exist."""

    session_port: SessionRuntimePort
    availability_check: Optional[Callable[[], object]]
    admin_port: Optional[ConfigurationAdminPort]
    admin_token: Optional[str]
    trace_port: Optional[TraceReadPort]
    dashboard_port: Optional[DashboardReadPort]

    def __init__(
        self,
        session_port: SessionRuntimePort,
        availability_check: Optional[Callable[[], object]] = None,
        admin_port: Optional[ConfigurationAdminPort] = None,
        admin_token: Optional[str] = None,
        trace_port: Optional[TraceReadPort] = None,
        dashboard_port: Optional[DashboardReadPort] = None,
    ) -> None:
        self.session_port = session_port
        self.availability_check = availability_check
        self.admin_port = admin_port
        self.admin_token = admin_token
        self.trace_port = trace_port
        self.dashboard_port = dashboard_port

    def register_routes(self, app: FastAPI) -> None:
        """Puts every endpoint on the application: /health and /available, /session/*, and /admin/* when the admin routes are on."""
        HealthRoutes(
            app,
            self.session_port,
            self.availability_check,
        )
        SessionRoutes(
            app,
            self.session_port,
        )
        if self.admin_port is not None and self.admin_token:
            AdminRoutes(
                app,
                self.admin_port,
                self.admin_token,
            )
        if self.trace_port is not None and self.admin_token:
            TraceRoutes(
                app,
                self.trace_port,
                self.admin_token,
            )
        if self.dashboard_port is not None and self.admin_token:
            DashboardRoutes(
                app,
                self.dashboard_port,
                self.admin_token,
            )
