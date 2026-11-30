import re
from dataclasses import dataclass
from datetime import date

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue

_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


# Used by: `Profile`; the tests also use it.
# Path: engine/domain/base_objects/profile/profile.py
# Used for: The day of the last real run of a profile (`tested`, written as `YYYY-MM-DD` by `scripts/run_profile.py`).
@dataclass(frozen=True)
class TestedOn:
    """The day of the last real run of a profile (`tested`, written as `YYYY-MM-DD` by `scripts/run_profile.py`). A note for people: it is not part of the
    profile hash and changes nothing a profile does."""
    __test__ = False        # not a test class, whatever pytest thinks of the name

    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not _DAY.fullmatch(self.value):
            raise InvalidValue(f"tested must be a day written YYYY-MM-DD or nothing, not {self.value!r}.")
        try:
            date.fromisoformat(self.value)
        except ValueError:
            raise InvalidValue(f"tested must be a real day written YYYY-MM-DD, not {self.value!r}.") from None
