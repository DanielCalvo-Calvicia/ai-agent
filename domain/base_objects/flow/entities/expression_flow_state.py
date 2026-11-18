from dataclasses import dataclass, field
from typing import List

from domain.base_objects.flow.entities.flow_state import FlowState
from domain.base_objects.movement.movement import Movement
from domain.base_objects.movement.value_objects.emotion import DEFAULT_EMOTION, Emotion
from domain.base_objects.movement.value_objects.intensity import DEFAULT_INTENSITY, Intensity


@dataclass
class ExpressionFlowState(FlowState):
    """The state of the expression flow: the exchange (`message` is what the user said, `reply` what the robot answers), the emotion found in it
    and the movements built from it."""
    reply: str = ""                                                          # what the robot answers
    speech_seconds: float = 0.0                                              # how long the robot will speak it (an estimate from its text)
    emotion: Emotion = DEFAULT_EMOTION                                       # what the emotion reader found in the exchange
    intensity: Intensity = field(default_factory=lambda: DEFAULT_INTENSITY)
    improvised: List[Movement] = field(default_factory=list)                 # movements the emotion reader suggested on its own (optional, a few)
    movements: List[Movement] = field(default_factory=list)                  # the gesture the builder made (empty when the validator refused it)

    @classmethod
    def cast(cls, state: FlowState) -> "ExpressionFlowState":
        """The expression flow's state. Its flow always builds one: anything else is a wiring mistake (TypeError)."""
        if not isinstance(state, cls):
            raise TypeError(f"the expression flow needs an ExpressionFlowState, got {type(state).__name__}")
        return state
