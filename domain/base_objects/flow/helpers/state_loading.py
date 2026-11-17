from dataclasses import fields

from domain.base_objects.flow.entities.flow_state import FlowState
from domain.base_objects.llm.response.response import Response


def load_from(state: FlowState, response: Response) -> None:
    """Takes every structured part of a step's response (the triage starts the state this way)."""
    state.intent = response.intent
    state.user_goal = response.user_goal
    state.mcp_routing = response.mcp_routing
    state.task_category = response.task_category
    state.actions = response.actions
    state.missing_information = response.missing_information
    state.constraints = response.constraints
    state.safety_and_validation = response.safety_and_validation
    state.next_step = response.next_step


def as_response(state: FlowState) -> Response:
    """The structured parts of the run as one Response (the other side of `load_from`): what a session keeps of a request."""
    return Response(
        intent=state.intent,
        user_goal=state.user_goal,
        mcp_routing=state.mcp_routing,
        task_category=state.task_category,
        actions=state.actions,
        missing_information=state.missing_information,
        constraints=state.constraints,
        safety_and_validation=state.safety_and_validation,
        next_step=state.next_step,
    )


def take_over(state: FlowState, other: FlowState) -> None:
    """Starts from what an earlier flow found out (the triage of the identification flow): every field the shared state has."""
    for shared in fields(FlowState):
        setattr(state, shared.name, getattr(other, shared.name))
