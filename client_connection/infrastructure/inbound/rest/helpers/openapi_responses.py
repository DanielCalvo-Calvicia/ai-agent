"""The OpenAPI description of the answers of a session route."""
from typing import Any, Dict, Optional


def openapi_responses(action: str, outcome: str, message: Optional[str], example_data: Dict[str, Any]) -> Dict[int, Dict[str, Any]]:
    """The OpenAPI description of the answers of a session route: the 200 envelope with an example, the validation error and the server error."""
    return {
        200: {
            "description": outcome,
            "content": {"application/json": {"example": {
                "action": action,
                "status": "success",
                "status_code": 200,
                "message": message,
                "data": {**example_data, "success": True, "error_code": None},
                "timestamp": 1743850800.0,
            }}},
        },
        422: {"description": "Validation error: missing or invalid fields"},
        500: {"description": "Internal server error"},
    }
