from typing import Callable, Optional

import anyio.to_thread
from fastapi import FastAPI
from shared_logging import get_logger

from client_connection.application.ports.outbound.session_runtime_port import SessionRuntimePort
from contracts.api.microservices.common.availability import AvailabilityResponse
from contracts.api.microservices.common.health_check import HealthCheckResponse
from client_connection.infrastructure.inbound.rest.response.envelope import Envelope

logger = get_logger(__name__)


# Used by: `RestHandler`.
# Path: client_connection/infrastructure/inbound/rest/rest_handler.py
# Used for: GET /health and GET /available.
class HealthRoutes:
    """GET /health and GET /available. Neither calls a model."""

    app: FastAPI
    session_port: SessionRuntimePort
    availability_check: Optional[Callable[[], object]]

    def __init__(self, app: FastAPI, session_port: SessionRuntimePort, availability_check: Optional[Callable[[], object]] = None) -> None:
        """`availability_check` is optional and blocking: it runs (in a worker thread) on every /available call, only to log."""
        self.app = app
        self.session_port = session_port
        self.availability_check = availability_check
        self.register()

    def register(self) -> None:
        @self.app.get(
            "/health",
            tags=["Health"],
            summary="Service health",
            description="Answers as long as the service is up. Does not call any LLM.",
        )
        async def health():
            return Envelope.success(
                "health",
                "ai-agent is running",
                HealthCheckResponse(healthy=True),
            )

        @self.app.get(
            "/available",
            tags=["Health"],
            summary="Service availability",
            description="Whether a language model provider is configured well enough to attempt a call. Does not call any LLM.",
        )
        async def available():
            if self.availability_check:
                try:
                    await anyio.to_thread.run_sync(self.availability_check)
                except Exception as error:
                    logger.warning(
                        "The optional availability check failed",
                        error_type=type(error).__name__,
                    )
            try:
                is_available = self.session_port.is_available()
            except Exception as availability_error:
                return Envelope.failure(
                    "check_availability",
                    f"Failed to check availability: {str(availability_error)}",
                )
            reason = None
            if not is_available:
                reason = "no language model provider is configured"
            return Envelope.success(
                "check_availability",
                "Availability checked successfully",
                AvailabilityResponse(is_available=is_available, reason=reason),
            )
