from typing import Optional

from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class SessionName(NonBlankText):
    """The name of the chat a session belongs to: it groups the messages of one chat in the cost tracker. A session may have none."""
    label = "Session name"

    @classmethod
    def of(cls, text: Optional[str]) -> Optional["SessionName"]:
        """From what a request carries: a name, or nothing when the text is missing or blank (a blank name counts as no name)."""
        return cls(text.strip()) if isinstance(text, str) and text.strip() else None
