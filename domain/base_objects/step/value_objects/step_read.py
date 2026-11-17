from dataclasses import dataclass
from typing import Any, Dict, Union

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.step.value_objects.state_field import StateField


@dataclass(frozen=True)
class StepRead:
    """One field a step reads: the state field, the key the model is told it under, and whether it may be missing (no step before has to write it).

    In a declaration it is written `"field"`, `"field?"` (it may be missing) or `{"key": "field"}` / `{"key": "field?"}` (told under another key).
    """
    key: str
    field: StateField
    optional: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or not self.key.strip():
            raise InvalidValue("The key a step is told a field under cannot be empty.")
        if not isinstance(self.optional, bool):
            raise InvalidValue(f"optional must be true or false, not {self.optional!r}.")

    @classmethod
    def from_entry(cls, entry: Union[str, Dict[str, str]]) -> "StepRead":
        """From the entry of the `reads` of a declaration."""
        if isinstance(entry, str):
            key, text = entry.rstrip("?"), entry
        elif isinstance(entry, dict) and len(entry) == 1 and all(isinstance(k, str) and isinstance(v, str) for k, v in entry.items()):
            key, text = next(iter(entry.items()))
        else:
            raise InvalidValue(f"reads: {entry!r} must be a field name (`field?` when it may be missing) or {{\"key\": \"field\"}}")
        return cls(key, StateField(text.rstrip("?")), text.endswith("?"))

    def to_entry(self) -> Any:
        """The entry as a declaration writes it."""
        name = self.field.value + ("?" if self.optional else "")
        return name if self.key == self.field.value else {self.key: name}
