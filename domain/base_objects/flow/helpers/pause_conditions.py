from typing import Callable, Dict

from domain.base_objects.flow.entities.flow_state import FlowState
from domain.base_objects.flow.helpers.state_pause_rules import needs_user_input
from domain.base_objects.flow.value_objects.pause_condition_name import PauseConditionName

# The named conditions a flow file may use in `pause_if`: each reads the state a step just wrote and says whether the flow must stop and ask the user.
CONDITIONS: Dict[PauseConditionName, Callable[[FlowState], bool]] = {
    PauseConditionName.NEEDS_USER_INPUT: needs_user_input,
}


def should_pause(condition: PauseConditionName, state: FlowState) -> bool:
    return CONDITIONS[condition](state)
