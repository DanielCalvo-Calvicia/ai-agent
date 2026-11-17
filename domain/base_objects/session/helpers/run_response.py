from typing import Optional

from domain.base_objects.flow.entities.flow_result import FlowResult
from domain.base_objects.flow.entities.flow_state import FlowState
from domain.base_objects.flow.helpers.state_loading import as_response
from domain.base_objects.llm.response.response import Response


def response_of(result: FlowResult) -> Optional[Response]:
    """The structured Response a run ends with, or None when it has no `user_goal` (a run of plain code: the movement of a profile that got no
    classification, the gesture). A request adds a history entry only when it has one."""
    state = result.state
    if not isinstance(state, FlowState) or state.user_goal is None:
        return None
    return as_response(state)
