from dataclasses import dataclass
from typing import Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.session_objects.profile_access.value_objects.access_reason import AccessReason


# Used by: `decide_access()`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/profile_access/helpers/decide_access.py
# Used for: Whether a request may run the profile it asked for: allowed (no reason), or refused with the reason that goes to the log.
@dataclass(frozen=True)
class AccessDecision:
    """Whether a request may run the profile it asked for: allowed (no reason), or refused with the reason that goes to the log."""
    reason: Optional[AccessReason] = None

    def __post_init__(self) -> None:
        if self.reason is not None and not isinstance(self.reason, AccessReason):
            raise InvalidValue(f"The reason of a refusal must be an AccessReason, not {self.reason!r}.")

    @classmethod
    def granted(cls) -> "AccessDecision":
        return cls()

    @classmethod
    def refused(cls, reason: AccessReason) -> "AccessDecision":
        if not isinstance(reason, AccessReason):
            raise InvalidValue(f"A refusal needs an AccessReason, not {reason!r}.")
        return cls(reason)

    @property
    def allowed(self) -> bool:
        return self.reason is None
