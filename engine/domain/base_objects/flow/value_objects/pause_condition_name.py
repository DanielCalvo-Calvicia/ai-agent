from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState


# Used by: `RunnableStep`, `StepRef`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/flow_run/value_objects/runnable_step.py, engine/domain/base_objects/flow/value_objects/step_ref.py
# Used for: The fixed list of named conditions a flow file may use in `pause_if` (Q07-2): a developer adds one here and in `holds`; a flow cannot invent one.
class PauseConditionName(ValueEnum):
    """The fixed list of named conditions a flow file may use in `pause_if` (Q07-2): a developer adds one here and in `holds`; a flow cannot invent one.
    A condition reads the state a step just wrote and says whether the flow must stop and ask the user."""
    NEEDS_USER_INPUT = "needs_user_input"

    def holds(self, state: FlowState) -> bool:
        """Whether the flow must stop after the step that just wrote `state` and ask the user, by this condition of its `pause_if`."""
        if self is PauseConditionName.NEEDS_USER_INPUT:
            return state.needs_user_input()
        raise NotImplementedError(self.value)       # a new condition is added here, with its test
