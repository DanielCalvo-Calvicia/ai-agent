from engine.domain.base_objects.flow.value_objects.pause_condition_name import PauseConditionName
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState


def pause_condition_holds(condition: PauseConditionName, state: FlowState) -> bool:
    """Whether the flow must stop after the step that just wrote `state` and ask the user, by this condition of its `pause_if`.

    The flow file names a condition (`PauseConditionName`, the engine); the rule that reads the state of a run is the runtime's. A new condition is added to the enum and here,
    with its test.
    """
    if condition is PauseConditionName.NEEDS_USER_INPUT:
        return state.needs_user_input()
    raise NotImplementedError(condition.value)
