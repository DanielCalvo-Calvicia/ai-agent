from dataclasses import dataclass
from typing import Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `Intent`; the tests also use it.
# Path: engine/domain/base_objects/llm/_shared/intent/intent.py
# Used for: the field `intent.secondary` of the answer schema the models write.
@dataclass(frozen=True)
class SecondaryIntents:
    """schema: intent.secondary. Other things the user may be after: a list of texts, empty when there are none."""
    values: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if isinstance(self.values, str) or not isinstance(self.values, (list, tuple)):
            raise InvalidValue(f"The secondary intents must be a list of texts, not {self.values!r}.")
        if not all(isinstance(intent_text, str) for intent_text in self.values):
            raise InvalidValue(f"Every secondary intent must be a text: {list(self.values)!r}.")
        object.__setattr__(
            self,
            "values",
            tuple(self.values),
        )
