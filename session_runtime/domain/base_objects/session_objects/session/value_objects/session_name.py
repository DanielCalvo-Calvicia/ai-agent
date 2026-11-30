from typing import Optional

from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `Session`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/session/session.py
# Used for: The name of the chat a session belongs to: it groups the messages of one chat in the cost tracker.
class SessionName(NonBlankText):
    """The name of the chat a session belongs to: it groups the messages of one chat in the cost tracker. A session may have none."""
    label = "Session name"

    @classmethod
    def of(cls, text: Optional[str]) -> Optional["SessionName"]:
        """From what a request carries: a name, or nothing when the text is missing or blank (a blank name counts as no name)."""
        if isinstance(text, str) and text.strip():
            return cls(text.strip())
        return None
