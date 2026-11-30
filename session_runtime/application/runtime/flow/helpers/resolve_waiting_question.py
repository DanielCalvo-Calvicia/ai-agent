from typing import Optional

from shared_logging import get_logger

from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from engine.domain.base_objects.profile.value_objects.profile_name import ProfileName
from session_runtime.domain.base_objects.session_objects.session.session import Session
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_id import PauseId
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_refusal import PauseRefusal
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_resolution import PauseResolution

logger = get_logger(__name__)


# Used by: `MessageService`; the tests also use it.
# Path: session_runtime/application/runtime/session/message_service.py
# Used for: What a message does to the question its session is waiting an answer to (`Session.resolve_pause` of the domain): the right `pause_id` and the same
# profile resume the run; another id, or nothing waiting, is `PAUSE_NOT_FOUND`; the ...
def resolve_waiting_question(session: Session, request: MessageReceivedRequestDTO, profile: ProfileName) -> PauseResolution:
    """What a message does to the question its session is waiting an answer to (`Session.resolve_pause` of the domain): the right `pause_id` and the same profile resume the run;
    another id, or nothing waiting, is `PAUSE_NOT_FOUND`; the right id with another profile is `PROFILE_MISMATCH` (the run stays paused); a message with no id that names a
    profile throws the waiting question away; a LEGACY message (no profile, no id) answers it as before. An id that is blank cannot be the waiting one. It was `_question`,
    then `PauseGate.resolve`: it stores nothing, so it is a function."""
    if request.pause_id is not None and not request.pause_id.strip():
        return PauseResolution(refusal=PauseRefusal.PAUSE_NOT_FOUND)
    given: Optional[PauseId] = None
    if request.pause_id is not None:
        given = PauseId(request.pause_id)
    resolution = session.resolve_pause(given, profile, request.profile is not None)
    if resolution.discarded:
        logger.warning(
            "A waiting question was discarded: the message had no pause_id",
            session_id=session.session_id.value,
        )
    return resolution
