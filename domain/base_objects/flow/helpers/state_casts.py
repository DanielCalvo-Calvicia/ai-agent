from domain.base_objects.flow.entities.expression_flow_state import ExpressionFlowState
from domain.base_objects.flow.entities.flow_state import FlowState
from domain.base_objects.flow.entities.motion_flow_state import MotionFlowState


def as_motion(state: FlowState) -> MotionFlowState:
    """The movement flow's state. Its steps are typed with the shared state, but the flow always builds a MotionFlowState: anything else is a wiring mistake (TypeError)."""
    if not isinstance(state, MotionFlowState):
        raise TypeError(f"the movement flow needs a MotionFlowState, got {type(state).__name__}")
    return state


def as_expression(state: FlowState) -> ExpressionFlowState:
    """The expression flow's state. Its flow always builds one: anything else is a wiring mistake (TypeError)."""
    if not isinstance(state, ExpressionFlowState):
        raise TypeError(f"the expression flow needs an ExpressionFlowState, got {type(state).__name__}")
    return state
