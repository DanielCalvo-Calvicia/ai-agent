from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `Session`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/session/session.py
# Used for: The id of a started session, as the client holds it.
class SessionId(NonBlankText):
    """The id of a started session, as the client holds it. Making one (a random id) is the application's; here it is only a text that is not blank."""
    label = "Session id"
