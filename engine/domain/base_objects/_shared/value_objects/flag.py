from dataclasses import dataclass
from typing import ClassVar

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `Blocking`, `ReadyToExecute`, `RequiresConfirmation`, `Sensitive`.
# Path: domain/base_objects/llm/response/missing_information/value_objects/blocking.py,
# domain/base_objects/llm/response/next_step/value_objects/ready_to_execute.py,
# domain/base_objects/llm/response/safety_and_validation/value_objects/requires_confirmation.py,
# domain/base_objects/llm/response/safety_and_validation/value_objects/sensitive.py
# Used for: The base of the value objects that are one true-or-false (`Sensitive`, `Blocking`, `ReadyToExecute`...).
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
