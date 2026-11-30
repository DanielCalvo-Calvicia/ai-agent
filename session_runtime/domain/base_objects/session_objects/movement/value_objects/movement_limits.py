import math
from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `CodeStepContext`, `GestureBuilder`, `MotionValidator`, `FlowBuilder`, `movement_limits`, `build_gesture()`, `too_far()`, `too_many_movements()`,
# `too_much_in_total()`, `refusal_for()`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/code_step_context.py, session_runtime/application/runtime/steps/code/gesture_builder.py,
# session_runtime/application/runtime/steps/code/motion_validator.py, session_runtime/application/selector/flow_builder.py,
# session_runtime/domain/base_objects/session_objects/movement/value_objects/movement_limits.py, session_runtime/domain/operations/gesture/build_gesture.py,
# session_runtime/domain/operations/movement/refusal_texts.py, session_runtime/domain/operations/movement/refuse_movements.py
# Used for: How much the robot may be asked to move in one go.
@dataclass(frozen=True)
class MovementLimits:
    """How much the robot may be asked to move in one go. The rule that applies them is operations/movement."""
    max_movements: int = 20                    # movements in one sequence
    max_degrees_per_movement: float = 360.0    # one movement, in either sign
    max_total_rotation: float = 3600.0         # the sum of |degrees| of the whole sequence

    def __post_init__(self) -> None:
        if isinstance(
            self.max_movements,
            bool,
        ) or not isinstance(
            self.max_movements,
            int,
        ) or self.max_movements < 1:
            raise InvalidValue(f"max_movements must be a whole number of one or more, not {self.max_movements!r}.")
        for name in ("max_degrees_per_movement", "max_total_rotation"):
            limit = getattr(self, name)
            if isinstance(
                limit,
                bool,
            ) or not isinstance(
                limit,
                (int, float),
            ) or not math.isfinite(limit) or limit <= 0:
                raise InvalidValue(f"{name} must be a finite number above zero, not {limit!r}.")


DEFAULT_MOVEMENT_LIMITS = MovementLimits()
