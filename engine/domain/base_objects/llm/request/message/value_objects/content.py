from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `Message`; the tests also use it.
# Path: engine/domain/base_objects/llm/request/message/message.py
# Used for: The text of a message: not blank.
@dataclass(frozen=True)
class Content:
    """The text of a message: not blank. It holds the user's words and the texts of the call, so it is never logged."""
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise InvalidValue("Message content cannot be empty.")
