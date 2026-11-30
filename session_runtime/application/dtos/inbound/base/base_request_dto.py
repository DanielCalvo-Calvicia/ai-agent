from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# Used by: `EndSessionRequestDTO`, `MessageReceivedRequestDTO`, `StartSessionRequestDTO`.
# Path: session_runtime/application/dtos/inbound/end_session/end_session_request_dto.py,
# session_runtime/application/dtos/inbound/message/message_received_request_dto.py,
# session_runtime/application/dtos/inbound/start_session/start_session_request_dto.py
# Used for: What every request of the HTTP layer carries.
class BaseRequestDTO(BaseModel):
    """What every request of the HTTP layer carries. `request_id` and `timestamp` are None when the client sent none: the service makes the id through
    `IdsPort` and nothing reads the timestamp (the old defaults called `uuid4` and `utcnow` here, which the application may not do)."""
    model_config = ConfigDict(extra="forbid")

    request_id: Optional[UUID] = None
    user_id: str = Field(..., min_length=3, max_length=128)
    correlation_id: Optional[str] = Field(
        default=None,
        description="Used for distributed tracing across services",
    )
    metadata: Optional[Dict[str, Any]] = None
    timestamp: Optional[datetime] = None
