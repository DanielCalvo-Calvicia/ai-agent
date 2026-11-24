from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `resolve_waiting_question()`, `MessageService`, `Pause`, `Session`; the tests also use it.
# Path: session_runtime/application/runtime/flow/helpers/resolve_waiting_question.py, session_runtime/application/runtime/session/message_service.py,
# session_runtime/domain/base_objects/session_objects/session/value_objects/pause.py, session_runtime/domain/base_objects/session_objects/session/session.py
# Used for: The id of a question the service is waiting an answer to: the answer must carry it back, so a late or foreign answer is not taken for the right one.
class PauseId(NonBlankText):
    """The id of a question the service is waiting an answer to: the answer must carry it back, so a late or foreign answer is not taken for the right one.
    Making one is the application's (a random id); here it is only a text that is not blank."""
    label = "Pause id"
