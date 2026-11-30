from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `resolve_waiting_question()`, `message_service`, `Session`, `PauseResolution`; the tests also use it.
# Path: session_runtime/application/runtime/flow/helpers/resolve_waiting_question.py, session_runtime/application/runtime/session/message_service.py,
# session_runtime/domain/base_objects/session_objects/session/session.py,
# session_runtime/domain/base_objects/session_objects/session/value_objects/pause_resolution.py
# Used for: Why a message that carries a `pause_id` cannot answer the waiting question.
class PauseRefusal(ValueEnum):
    """Why a message that carries a `pause_id` cannot answer the waiting question. The HTTP layer turns them into `PAUSE_NOT_FOUND` and `PROFILE_MISMATCH`."""
    PAUSE_NOT_FOUND = "pause_not_found"        # nothing is waiting, or the id is not the waiting one
    PROFILE_MISMATCH = "profile_mismatch"      # the id is right but another profile asks: the run stays paused
