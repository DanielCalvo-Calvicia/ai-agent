from dataclasses import dataclass
from typing import ClassVar

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class NonBlankText:
    """The base of the value objects that are one text that is never blank (`Summary`, `ActionId`, `ToolName`...).

    A subclass is a one-line class that names itself in `label`, so the message of a refusal says which value was wrong.
    """
    value: str
    label: ClassVar[str] = "The text"

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise InvalidValue(f"{self.label} cannot be empty.")
