"""Turns a failure of a route into the error envelope, and the refusal of an admin call into a 401."""
from typing import Optional

from fastapi.responses import JSONResponse

from client_connection.infrastructure.inbound.rest.response.envelope import Envelope
from contracts.api.common.envelope import ApiEnvelope

UNAUTHORIZED = 401


def map_error(action: str, error: Exception, label: Optional[str] = None) -> JSONResponse:
    """Translates a failure of a route into the error envelope: `Failed to <label>: <reason>`, with the label made from the action when none is given."""
    action_label = label or action.replace("_", " ")
    return Envelope.failure(
        action,
        f"Failed to {action_label}: {str(error)}",
    )


def unauthorized() -> JSONResponse:
    """The answer to a call of an admin route without the right token: 401 and no detail."""
    return JSONResponse(
        status_code=UNAUTHORIZED,
        content=ApiEnvelope.failure("admin", "Unauthorized.", UNAUTHORIZED).to_dict(),
    )
