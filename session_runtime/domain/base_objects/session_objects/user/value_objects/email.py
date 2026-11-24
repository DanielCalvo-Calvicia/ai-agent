from dataclasses import dataclass, field

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


def _is_plausible_email(text: str) -> bool:
    """Check basic address shape only; the domain and deliverability are not verified."""
    if any(character.isspace() for character in text):
        return False
    local, separator, domain = text.partition("@")
    return bool(separator) and bool(local) and bool(domain) and "@" not in domain


# Used by: `User`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/user/user.py
# Used for: The email address of a user, when the client gave one.
@dataclass(frozen=True)
class Email:
    """The email address of a user, when the client gave one. Plausible in shape, not verified.

    Personal data: never logged (its repr hides it).
    """
    value: str = field(repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not _is_plausible_email(self.value):
            raise InvalidValue("An email must look like name@domain, with no spaces.")

    def __str__(self) -> str:
        return self.value
