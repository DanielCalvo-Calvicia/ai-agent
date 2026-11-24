from domain.base_objects.llm.response.response import Response
from domain.base_objects.flow.entities.flow_state import FlowState


def load_from_response(state: FlowState, response: Response) -> None:
    """The triage answer starts the state: every part it carries is taken."""
    state.load_from(response)
