from typing import Any, Dict, List, Optional

from pydantic import Field

from session_runtime.application.dtos.inbound.base.base_response_dto import BaseResponseDTO
from session_runtime.domain.base_objects.session_objects.movement.movement import Movement


# Used by: `SessionRuntimePort`, `SessionRuntimeAdapter`, `message_response_of()`, `SessionInboundPort`, `failed_answer()`, `refused_answer()`,
# `MessageService`, `SessionService`, `response_event_data()`, `SessionLinkAdapter`; the tests also use it.
# Path: client_connection/application/ports/outbound/session_runtime_port.py,
# client_connection/infrastructure/outbound/session_runtime_link/session_runtime_adapter.py,
# session_runtime/application/mappers/inbound/message/message_response_mapper.py, session_runtime/application/ports/inbound/session_port.py,
# session_runtime/application/runtime/messages/helpers/failure_answers.py, session_runtime/application/runtime/session/message_service.py,
# session_runtime/application/runtime/session/session_service.py, session_runtime/application/runtime/trace/helpers/message_events.py and 1 more files
# Used for: the answer of `POST /session/message`: what to say, the movements and whether the agent waits for the user.
class MessageReceivedResponseDTO(BaseResponseDTO):
    response: str
    # The movement sequence, in execution order: the movement flow's validated one, or the gesture of the reply.
    movements: List[Movement] = Field(default_factory=list)
    # True when `movements` are an expressive gesture that goes with `response`, not movements the user asked for.
    gesture: bool = False
    # True when `response` is a question for the user: the flow is paused until they answer.
    awaiting_user_input: bool = False
    # The flow that produced the answer: identification, conversation, special, movement or expression.
    flow: str = ""
    # Only when the request named a profile: the profile that ran.
    profile: Optional[str] = None
    # Only when the request asked `return: full` (or the profile does): the Response of the run as JSON.
    output: Optional[Dict[str, Any]] = None
    # Only when `awaiting_user_input` is true: the id to send back with the answer.
    pause_id: Optional[str] = None
    # Only when a question waiting for the user was discarded because this message had no pause_id.
    discarded_pause: bool = False
