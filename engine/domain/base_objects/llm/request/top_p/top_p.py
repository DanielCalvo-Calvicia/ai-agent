import math
from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue

MIN_TOP_P = 0.0
MAX_TOP_P = 1.0


# Used by: `request_of()`, `Request`, `_default_top_p()`; the tests also use it.
# Path: engine/application/mappers/inbound/model_call/model_call_mappers.py, engine/domain/base_objects/llm/request/request.py
# Used for: The share of the likeliest words a model may choose from: a number from 0 to 1 (both included).
@dataclass(frozen=True)
class TopP:
    """The share of the likeliest words a model may choose from: a number from 0 to 1 (both included). 1 means no limit."""
    value: float = 1.0

    def __post_init__(self) -> None:
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)):
            raise InvalidValue(f"TopP must be a number, not {self.value!r}.")
        if not math.isfinite(self.value) or not (MIN_TOP_P <= self.value <= MAX_TOP_P):
            raise InvalidValue(f"TopP must be between {MIN_TOP_P} and {MAX_TOP_P}.")
