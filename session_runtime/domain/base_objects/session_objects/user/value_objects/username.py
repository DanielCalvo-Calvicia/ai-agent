from dataclasses import dataclass, field

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `User`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/user/user.py
# Used for: The name a user starts a session with.
@dataclass(frozen=True)
class Username:
    """The name a user starts a session with. Required, never blank. Personal data: never logged (its repr hides it)."""
    value: str = field(repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise InvalidValue("A username cannot be empty.")

    def __str__(self) -> str:
        return self.value
