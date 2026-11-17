from dataclasses import dataclass

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class Content:
    """The text of a message: not blank. It holds the user's words and the texts of the call, so it is never logged."""
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise InvalidValue("Message content cannot be empty.")
