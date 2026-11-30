from typing import Dict, Iterable, List, Type

from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState
from engine.domain.base_objects.llm.request.message.message import Message

# The state a flow starts with follows its steps: a flow with the motion planner starts a MotionFlowState, one with the emotion reader an
# ExpressionFlowState, any other the shared FlowState.
STATE_OF_STEP: Dict[str, Type[FlowState]] = {
    "motion_planner": MotionFlowState,
    "emotion_reader": ExpressionFlowState,
}


def state_class_for(step_names: Iterable[str]) -> Type[FlowState]:
    """The class of the state of a flow that runs these steps: the one of the first step that needs its own, else the shared one."""
    for name in step_names:
        if name in STATE_OF_STEP:
            return STATE_OF_STEP[name]
    return FlowState


def new_state(step_names: Iterable[str], message: str, history: List[Message]) -> FlowState:
    """The state a new message starts with in a flow that runs these steps: the user message and the earlier turns."""
    return state_class_for(step_names)(message=message, history=history)
