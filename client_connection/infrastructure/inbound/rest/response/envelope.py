"""The JSON shape of every answer is the project contract ``ApiEnvelope``; ``data`` is the endpoint's contract dataclass (``contracts.api.microservices.ai_agent``),
matching every other OBLIVION service."""
from typing import Any

from fastapi import status
from fastapi.responses import JSONResponse

from contracts.api.common.envelope import ApiEnvelope


# Used by: `map_error()`, `AdminRoutes`, `DashboardRoutes`, `HealthRoutes`, `SessionRoutes`, `TraceRoutes`; the tests also use it.
# Path: client_connection/infrastructure/inbound/rest/errors/map_error.py, client_connection/infrastructure/inbound/rest/routes/admin_routes.py,
# client_connection/infrastructure/inbound/rest/routes/dashboard_routes.py, client_connection/infrastructure/inbound/rest/routes/health_routes.py,
# client_connection/infrastructure/inbound/rest/routes/session_routes.py, client_connection/infrastructure/inbound/rest/routes/trace_routes.py
# Used for: building the answer envelope (`action`, `status`, `message`, `data`, `timestamp`) that every route returns.
class Envelope:
    @staticmethod
    def success(action: str, message: str, payload: Any = None, *, ok: bool = True, code: int = status.HTTP_200_OK) -> JSONResponse:
        """``ok=False`` reports an error status for a request that was understood but not carried out. Both cases answer HTTP 200 (``code``): callers must read the
        envelope's ``status`` / ``data.success``, not the transport status code, for this family of outcomes."""
        if ok:
            envelope = ApiEnvelope.success(
                action,
                message,
                payload,
                status_code=code,
            )
        else:
            envelope = ApiEnvelope.failure(
                action,
                message,
                code,
                payload,
            )
        return JSONResponse(
            status_code=code,
            content=envelope.to_dict(),
        )

    @staticmethod
    def failure(action: str, message: str) -> JSONResponse:
        code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return JSONResponse(
            status_code=code,
            content=ApiEnvelope.failure(action, message, code).to_dict(),
        )
