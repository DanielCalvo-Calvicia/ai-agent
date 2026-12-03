from typing import Any, Dict, Literal, Optional

from pydantic import ConfigDict, Field

from session_runtime.application.dtos.inbound.base.base_request_dto import BaseRequestDTO


# Used by: `SessionRuntimePort`, `SessionRoutes`, `SessionRuntimeAdapter`, `message_response_of()`, `SessionInboundPort`, `resolve_waiting_question()`,
# `MessageService`, `SessionService`, `accepted_event_data()`, `ConfigurationSelector` and 2 more; the tests also use it.
# Path: client_connection/application/ports/outbound/session_runtime_port.py, client_connection/infrastructure/inbound/rest/routes/session_routes.py,
# client_connection/infrastructure/outbound/session_runtime_link/session_runtime_adapter.py,
# session_runtime/application/mappers/inbound/message/message_response_mapper.py, session_runtime/application/ports/inbound/session_port.py,
# session_runtime/application/runtime/flow/helpers/resolve_waiting_question.py, session_runtime/application/runtime/session/message_service.py,
# session_runtime/application/runtime/session/session_service.py and 4 more files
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
