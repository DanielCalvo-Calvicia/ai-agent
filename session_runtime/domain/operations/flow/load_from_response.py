from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState


def load_from_response(state: FlowState, response: Response) -> None:
    """The triage answer starts the state: every part it carries is taken."""
    state.load_from(response)
