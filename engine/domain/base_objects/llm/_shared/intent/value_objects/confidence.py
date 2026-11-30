from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue

MIN_CONFIDENCE = 0.0
MAX_CONFIDENCE = 1.0
DEFAULT_HIGH_CONFIDENCE = 0.75      # from this value up, an intent counts as high confidence


# Used by: `Intent`, `_zero_confidence()`; the tests also use it.
# Path: engine/domain/base_objects/llm/_shared/intent/intent.py
# Used for: the field `intent.confidence` of the answer schema the models write.
@dataclass(frozen=True)
class Confidence:
    """schema: intent.confidence. How sure the model is, a number from 0 to 1 (both included).

    The range is the schema's own (`minimum: 0`, `maximum: 1`) and the one the code already had.
    """
    value: float

    def __post_init__(self) -> None:
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)):
            raise InvalidValue(f"Confidence {self.value!r} must be a number.")
        if not (MIN_CONFIDENCE <= float(self.value) <= MAX_CONFIDENCE):
            raise InvalidValue(f"Confidence {self.value} must be between {MIN_CONFIDENCE} and {MAX_CONFIDENCE}.")
        object.__setattr__(
            self,
            "value",
            float(self.value),
        )

    def is_at_least(self, threshold: float = DEFAULT_HIGH_CONFIDENCE) -> bool:
        return self.value >= threshold
