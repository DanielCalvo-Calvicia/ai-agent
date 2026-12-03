from typing import Callable, Optional

from fastapi import FastAPI
from shared_logging import TracingMiddleware

from client_connection.application.ports.outbound.configuration_admin_port import ConfigurationAdminPort
from client_connection.infrastructure.inbound.rest.rest_handler import RestHandler
from client_connection.application.ports.outbound.dashboard_read_port import DashboardReadPort
from client_connection.application.ports.outbound.session_runtime_port import SessionRuntimePort
from client_connection.application.ports.outbound.trace_read_port import TraceReadPort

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
    docs_enabled: bool = False,
    trace_port: Optional[TraceReadPort] = None,
    dashboard_port: Optional[DashboardReadPort] = None,
) -> FastAPI:
    """The HTTP side: the FastAPI application with its routes and the tracing middleware. `/docs`, `/redoc` and `/openapi.json` exist only when `docs_enabled` (an internal
    route: `AI_AGENT_INTERNAL_DOCS=1`, ADR-023); otherwise they answer 404."""
    app = FastAPI(
        title="AI Agent API",
        version="1.0.0",
        description=DESCRIPTION,
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )
    RestHandler(
        session_port,
        availability_check,
        admin_port,
        admin_token,
        trace_port,
        dashboard_port,
    ).register_routes(app)
    app.add_middleware(TracingMiddleware)
    return app
