from dataclasses import dataclass, field
from typing import List

from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.movement.movement import Movement
from session_runtime.domain.base_objects.session_objects.movement.value_objects.emotion import DEFAULT_EMOTION, Emotion
from session_runtime.domain.base_objects.session_objects.movement.value_objects.intensity import DEFAULT_INTENSITY, Intensity


def _default_intensity() -> Intensity:
    return DEFAULT_INTENSITY


# Used by: `GestureBuilder`, `exchange_text()`, `StateInputs`, `new_state`, `gesture_of_the_state()`, `emotion_result()`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/gesture_builder.py, session_runtime/application/runtime/steps/helpers/named_functions.py,
# session_runtime/application/selector/state_inputs.py, session_runtime/domain/base_objects/session_objects/flow_run/helpers/new_state.py,
# session_runtime/domain/base_objects/session_objects/flow_run/helpers/result_builders.py, session_runtime/domain/operations/flow/emotion_result.py
# Used for: The state of the expression flow: the exchange (`message` is what the user said, `reply` what the robot answers), the emotion found in it and the
# movements built from it.
@dataclass
class ExpressionFlowState(FlowState):
    """The state of the expression flow: the exchange (`message` is what the user said, `reply` what the robot answers), the emotion found in it
    and the movements built from it."""
    reply: str = ""                                                          # what the robot answers
    speech_seconds: float = 0.0                                              # how long the robot will speak it (an estimate from its text)
    emotion: Emotion = DEFAULT_EMOTION                                       # what the emotion reader found in the exchange
    intensity: Intensity = field(default_factory=_default_intensity)
    improvised: List[Movement] = field(default_factory=list)                 # movements the emotion reader suggested on its own (optional, a few)
    movements: List[Movement] = field(default_factory=list)                  # the gesture the builder made (empty when the validator refused it)

    @classmethod
    def cast(cls, state: FlowState) -> "ExpressionFlowState":
        """The expression flow's state. Its flow always builds one: anything else is a wiring mistake (TypeError)."""
        if not isinstance(state, cls):
            raise TypeError(f"the expression flow needs an ExpressionFlowState, got {type(state).__name__}")
        return state
