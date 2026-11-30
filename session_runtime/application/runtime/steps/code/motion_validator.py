from session_runtime.application.runtime.steps.code.code_step_context import CodeStepContext
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState
from session_runtime.domain.operations.movement.refuse_movements import refusal_for
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import MovementLimits


# Used by: `code_steps`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/helpers/code_steps.py
# Used for: Checks that the movement sequence the planner wrote can be done.
class MotionValidator:
    """Checks that the movement sequence the planner wrote can be done. Plain code, no model, so it is cheap and always gives the same answer. One bad movement refuses the
    whole sequence: half of a choreography is never sent. A refusal carries a sentence the robot can say out loud. The rule and its sentences are `operations/movement`."""

    _limits: MovementLimits

    def __init__(self, context: CodeStepContext) -> None:
        self._limits = context.limits

    def run(self, state: FlowState) -> None:
        """A message that asked for no movement passes with nothing to move. Otherwise the sequence is kept or refused."""
        state = MotionFlowState.cast(state)
        if not state.motion_requested:
            state.movements = []
            return
        reason = refusal_for(state.movements, self._limits)
        if reason:
            state.movements = []
            state.motion_rejection = reason
