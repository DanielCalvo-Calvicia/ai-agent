from dataclasses import dataclass
from typing import ClassVar

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class Flag:
    """The base of the value objects that are one true-or-false (`Sensitive`, `Blocking`, `ReadyToExecute`...).

    Only a real bool is accepted: a text, a number or nothing is refused, so a model that answers "yes" is not read as true.
    """
    value: bool
    label: ClassVar[str] = "The value"

    def __post_init__(self) -> None:
        if not isinstance(self.value, bool):
            raise InvalidValue(f"{self.label} must be true or false, not {self.value!r}.")
