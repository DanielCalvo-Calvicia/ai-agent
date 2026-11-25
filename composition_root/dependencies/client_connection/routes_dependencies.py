from typing import Callable, Optional

from fastapi import FastAPI
from shared_logging import TracingMiddleware

from client_connection.application.ports.outbound.configuration_admin_port import ConfigurationAdminPort
from client_connection.infrastructure.inbound.http.admin_routes import AdminRoutes
from client_connection.infrastructure.inbound.http.health_routes import HealthRoutes
from client_connection.infrastructure.inbound.http.session_routes import SessionRoutes
from client_connection.application.ports.outbound.session_runtime_port import SessionRuntimePort

DESCRIPTION = (
    "Hexagonal-architecture AI Agent service.\n\n"
    "## Session workflow\n"
    "1. **POST /session/start** — create a session\n"
    "2. **POST /session/message** — send messages within the session\n"
    "3. **POST /session/end** — terminate the session\n"
)


def new_app(
    session_port: SessionRuntimePort,
    availability_check: Optional[Callable[[], object]] = None,
    admin_port: Optional[ConfigurationAdminPort] = None,
    admin_token: Optional[str] = None,
) -> FastAPI:
    """The HTTP side: the FastAPI application with its routes and the tracing middleware."""
    app = FastAPI(
        title="AI Agent API",
        version="1.0.0",
        description=DESCRIPTION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )
    HealthRoutes(app, session_port, availability_check)
    SessionRoutes(app, session_port)
    if admin_port is not None and admin_token:
        AdminRoutes(
            app,
            admin_port,
            admin_token,
        )         # without a token the admin routes do not exist
    app.add_middleware(TracingMiddleware)
    return app
