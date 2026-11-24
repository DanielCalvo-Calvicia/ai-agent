from typing import Callable, Optional

from fastapi import FastAPI
from shared_logging import TracingMiddleware

from session_runtime.application.ports.inbound.session_port import SessionInboundPort
from client_connection.infrastructure.inbound.http.health_routes import HealthRoutes
from client_connection.infrastructure.inbound.http.session_routes import SessionRoutes

DESCRIPTION = (
    "Hexagonal-architecture AI Agent service.\n\n"
    "## Session workflow\n"
    "1. **POST /session/start** — create a session\n"
    "2. **POST /session/message** — send messages within the session\n"
    "3. **POST /session/end** — terminate the session\n"
)


# Used by: `create_app()`; the tests also use it.
# Path: composition_root/create_app.py
# Used for: The HTTP side: the FastAPI application with its routes and the tracing middleware.
class InboundAdapters:
    """The HTTP side: the FastAPI application with its routes and the tracing middleware."""

    @staticmethod
    def attach(session_port: SessionInboundPort, availability_check: Optional[Callable[[], object]] = None) -> FastAPI:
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
        app.add_middleware(TracingMiddleware)
        return app
