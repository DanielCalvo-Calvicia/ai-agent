import math
from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue

MIN_TEMPERATURE = 0.0
MAX_TEMPERATURE = 1.0


# Used by: `request_of()`, `Request`, `_default_temperature()`, `RequestBuilder`; the tests also use it.
# Path: engine/application/mappers/inbound/model_call/model_call_mappers.py, engine/domain/base_objects/llm/request/request.py,
# session_runtime/application/runtime/llm/request_builder.py
# Used for: How random a model's answer is: a number from 0 to 1 (both included), as the code already limited it.
@dataclass(frozen=True)
class Temperature:
    """How random a model's answer is: a number from 0 to 1 (both included), as the code already limited it."""
    value: float

    def __post_init__(self) -> None:
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)):
            raise InvalidValue(f"Temperature must be a number, not {self.value!r}.")
        if not math.isfinite(self.value) or not (MIN_TEMPERATURE <= self.value <= MAX_TEMPERATURE):
            raise InvalidValue(f"Temperature must be between {MIN_TEMPERATURE} and {MAX_TEMPERATURE}.")
