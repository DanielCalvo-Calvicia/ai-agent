import math
from dataclasses import dataclass
from typing import Any, Mapping

from session_runtime.domain.base_objects.session_objects.movement.value_objects.direction import Direction


# Used by: `MessageReceivedResponseDTO`, `ExpressionFlowState`, `FlowResult`, `MotionFlowState`, `Gesture`, `emotion_result()`, `motion_plan_result()`,
# `_clean()`, `_returns()`, `build_gesture()` and 2 more; the tests also use it.
# Path: session_runtime/application/dtos/inbound/message/message_received_response_dto.py,
# session_runtime/domain/base_objects/session_objects/flow_run/entities/expression_flow_state.py,
# session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_result.py,
# session_runtime/domain/base_objects/session_objects/flow_run/entities/motion_flow_state.py,
# session_runtime/domain/base_objects/session_objects/movement/value_objects/gesture.py, session_runtime/domain/operations/flow/emotion_result.py,
# session_runtime/domain/operations/flow/motion_plan_result.py, session_runtime/domain/operations/gesture/build_gesture.py and 2 more files
# Used for: One arm movement of a sequence: which arm, how many degrees, and in which direction.
@dataclass(frozen=True)
class Movement:
    """One arm movement of a sequence: which arm, how many degrees, and in which direction.

    `degrees` is signed, so "left 90" followed by "left -90" brings the arm back. `pause_seconds` is how long to wait after the
    previous movement ends before this one starts (0 = at once); only an expressive gesture uses it.

    It does not check its own values on purpose: a movement comes from a model's answer, and the rule that refuses an unknown arm,
    a zero or an impossible turn (operations/movement) must be able to see it to answer the user in words.
    """
    arm: str
    degrees: float
    direction: str = Direction.FORWARD.value
    pause_seconds: float = 0.0

    @classmethod
    def from_model_item(cls, model_movement: Mapping[str, Any]) -> "Movement":
        """One movement as a model wrote it, read with no complaint so the rule that refuses it can answer in words: a `degrees` that is missing or is not a
        number becomes NaN, an arm or a direction that is missing becomes an empty text (any value is turned into text)."""
        raw = model_movement.get("degrees")
        try:
            if raw is not None and not isinstance(raw, bool):
                degrees = float(raw)
            else:
                degrees = math.nan
        except (TypeError, ValueError):
            degrees = math.nan
        return cls(
            arm=str(model_movement.get("arm", "")),
            degrees=degrees,
            direction=str(model_movement.get("direction", "")),
        )
