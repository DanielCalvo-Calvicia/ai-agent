from domain.base_objects.flow.entities.flow_state import FlowState
from domain.base_objects.llm.response.helpers.strip_markup import strip_markup


def final_text(state: FlowState) -> str:
    """The reply for the user: the expected outcome the last step wrote, with no stray markup (it is spoken aloud). Empty when no step wrote one."""
    if state.user_goal is not None:
        return strip_markup(state.user_goal.expected_outcome.value)
    return ""
