from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.step.value_objects.function_name import FunctionName

SLOTS = ("input", "apply", "extra")


# Used by: `Step`; the tests also use it.
# Path: engine/domain/base_objects/step/step.py
# Used for: The functions an LLM step names when a plain list of fields is not enough (`functions` of its declaration): `input` builds what the model is told,
# `apply` writes its answer to the state, `extra` adds to the context of a step run ...
@dataclass(frozen=True)
class StepFunctions:
    """The functions an LLM step names when a plain list of fields is not enough (`functions` of its declaration): `input` builds what the model is told,
    `apply` writes its answer to the state, `extra` adds to the context of a step run once per action. Each is optional."""
    input: Optional[FunctionName] = None
    apply: Optional[FunctionName] = None
    extra: Optional[FunctionName] = None

    @classmethod
    def from_dict(cls, definition: Mapping[str, Any]) -> "StepFunctions":
        for slot in definition:
            if slot not in SLOTS:
                raise InvalidValue(f"functions: unknown key {slot!r}. Keys: {', '.join(SLOTS)}")
        return cls(**{slot: FunctionName(name) for slot, name in definition.items()})

    def to_dict(self) -> Dict[str, str]:
        return {slot: getattr(
            self,
            slot,
        ).value for slot in SLOTS if getattr(
            self,
            slot,
        ) is not None}

    def is_empty(self) -> bool:
        return not self.to_dict()
