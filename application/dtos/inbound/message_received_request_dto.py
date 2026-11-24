from typing import Any, Dict, Literal, Optional

from pydantic import ConfigDict, Field

from application.dtos.inbound.base_request_dto import BaseRequestDTO


# Used by: `resolve_waiting_question()`, `ProfileGate`, `MessageService`, `SessionService`, `message_response_of()`, `SessionInboundPort`, `SessionRoutes`; the
# tests also use it.
# Path: application/engine/flow/helpers/resolve_waiting_question.py, application/engine/profile/profile_gate.py, application/engine/session/message_service.py,
# application/engine/session/session_service.py, application/mappers/inbound/helpers/message_response_mapper.py, application/ports/inbound/session_port.py,
# infrastructure/inbound/http/session_routes.py
# Used for: the body of `POST /session/message`: the session, the user's message and the optional profile fields.
class MessageReceivedRequestDTO(BaseRequestDTO):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    session_id: str
    message: str
    # Whether the movement flow announces a movement that goes ahead (Brain's setting, sent with every message).
    speak_movements: bool = True
    # The profile asked and its token. None: the `default` profile, which needs no token. The vendored `contracts` do not have
    # these fields yet (PR-005 section 6): ai-agent reads them from its own request model until they do.
    profile: Optional[str] = Field(default=None, max_length=64)
    token: Optional[str] = Field(default=None, max_length=256, repr=False)      # never logged
    # Fields of the state for the profile (the `Response` an earlier profile returned, or `reply` for the gesture). Data, never instructions.
    inputs: Optional[Dict[str, Any]] = None
    # `text`: only `response` (today's answer); `full`: also `output`, the Response of the run. None: the default of the profile.
    return_: Optional[Literal["text", "full"]] = Field(default=None, alias="return")
    # The id of the question this message answers, as the answer that paused returned it.
    pause_id: Optional[str] = Field(default=None, max_length=64)
    # A name for the metrics (trust-based).
    client: Optional[str] = Field(default=None, max_length=64)
