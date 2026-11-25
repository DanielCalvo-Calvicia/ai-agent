from typing import Callable, Optional

from fastapi import FastAPI

from composition_root.dependencies.client_connection.routes_dependencies import new_app
from session_runtime.application.ports.inbound.session_port import SessionInboundPort


def http_app(session_port: SessionInboundPort, availability_check: Optional[Callable[[], object]] = None) -> FastAPI:
    """The HTTP side of the service: the FastAPI application with its routes (`/session/*`, `/health`, `/available`) and the tracing middleware."""
    return new_app(session_port, availability_check)
