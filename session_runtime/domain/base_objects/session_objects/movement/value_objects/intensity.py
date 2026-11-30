from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue

MIN_INTENSITY = 1
MAX_INTENSITY = 5
DEFAULT_INTENSITY_VALUE = 3


# Used by: `ExpressionFlowState`, `_default_intensity()`, `intensity`, `emotion_result()`, `build_gesture()`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/flow_run/entities/expression_flow_state.py,
# session_runtime/domain/base_objects/session_objects/movement/value_objects/intensity.py, session_runtime/domain/operations/flow/emotion_result.py,
# session_runtime/domain/operations/gesture/build_gesture.py
# Used for: How strong an emotion is: a whole number from 1 (barely there) to 5 (very strong), the enum of `schema/response/expression/intensity.schema.json`.
@dataclass(frozen=True)
class Intensity:
    """How strong an emotion is: a whole number from 1 (barely there) to 5 (very strong), the enum of `schema/response/expression/intensity.schema.json`."""
    value: int = DEFAULT_INTENSITY_VALUE

    def __post_init__(self) -> None:
        if isinstance(
            self.value,
            bool,
        ) or not isinstance(
            self.value,
            int,
        ) or not (MIN_INTENSITY <= self.value <= MAX_INTENSITY):
            raise InvalidValue(f"The intensity must be a whole number from {MIN_INTENSITY} to {MAX_INTENSITY}, not {self.value!r}.")


DEFAULT_INTENSITY = Intensity()
