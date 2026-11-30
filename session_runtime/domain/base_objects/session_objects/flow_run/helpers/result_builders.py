from typing import Callable, Dict, Optional

from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_result import FlowResult
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState


def reply_of_the_state(state: FlowState) -> FlowResult:
    """The final text the last writer left: conversation, special and fast."""
    return FlowResult(reply=state.final_text())


def nothing_to_say(state: FlowState) -> FlowResult:
    """The identification flow only classifies: the state it ends with is what the caller needs."""
    return FlowResult(reply="")


def movements_of_the_state(state: FlowState) -> FlowResult:
    """What to say and the movements to run, in order. A refusal is always said. Movements that go ahead are announced only when `speak_movements`
    is on. When nothing moves and nothing was refused (the message was not a movement after all), the planner's line is said: the user must hear something."""
    state = MotionFlowState.cast(state)
    movements = tuple(state.movements)
    if state.motion_rejection:
        reply = state.motion_rejection
    elif movements and not state.speak_movements:
        reply = ""
    else:
        reply = state.spoken_reply
    return FlowResult(reply=reply, movements=movements)


def gesture_of_the_state(state: FlowState) -> FlowResult:
    """The gesture. The reply is not this flow's: the client keeps the one the answering profile wrote."""
    state = ExpressionFlowState.cast(state)
    return FlowResult(
        reply="",
        movements=tuple(state.movements),
        gesture=True,
    )


# The builder of a flow is the one of its `result_from` step; a step that is not here gives the final text.
RESULT_BUILDERS: Dict[str, Callable[[FlowState], FlowResult]] = {
    "triage_specialist": nothing_to_say,
    "motion_validator": movements_of_the_state,
    "gesture_builder": gesture_of_the_state,
}


def result_builder(result_from: Optional[str]) -> Callable[[FlowState], FlowResult]:
    return RESULT_BUILDERS.get(result_from or "", reply_of_the_state)
