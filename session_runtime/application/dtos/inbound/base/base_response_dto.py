from typing import Optional

from pydantic import BaseModel, ConfigDict


# Used by: `EndSessionResponseDTO`, `MessageReceivedResponseDTO`, `StartSessionResponseDTO`.
# Path: session_runtime/application/dtos/inbound/end_session/end_session_response_dto.py,
# session_runtime/application/dtos/inbound/message/message_received_response_dto.py,
# session_runtime/application/dtos/inbound/start_session/start_session_response_dto.py
# Used for: What every answer of the service carries: whether it worked, a technical message, an error code and the correlation id.
class BaseResponseDTO(BaseModel):
    """What every answer of the service carries: whether it worked, a technical message, an error code and the correlation id."""
    model_config = ConfigDict(extra="forbid")

    success: bool
    message: Optional[str] = None
    error_code: Optional[str] = None
    correlation_id: Optional[str] = None
