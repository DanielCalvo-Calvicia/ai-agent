from domain.base_objects.flow.entities.flow_state import FlowState
from domain.base_objects.llm.response.next_step.value_objects.next_step_status import NextStepStatus


def needs_user_input(state: FlowState) -> bool:
    """True when next_step signals the flow must pause for the user (`awaiting_user_input` or `awaiting_confirmation`).
    next_step is the authoritative control-flow object of a run."""
    return bool(state.next_step and state.next_step.status in (NextStepStatus.AWAITING_USER_INPUT, NextStepStatus.AWAITING_CONFIRMATION))


def needs_confirmation(state: FlowState) -> bool:
    """True when the flow waits for a yes or a no (next_step.status is `awaiting_confirmation`)."""
    return bool(state.next_step and state.next_step.status is NextStepStatus.AWAITING_CONFIRMATION)


def next_step_says_retry(state: FlowState) -> bool:
    """True when next_step.status is `retry` or `error`: the step asks to be run again."""
    return bool(state.next_step and state.next_step.status in (NextStepStatus.RETRY, NextStepStatus.ERROR))


def requires_confirmation(state: FlowState) -> bool:
    """True when the safety verdict says the user must agree before anything runs."""
    return bool(state.safety_and_validation and state.safety_and_validation.requires_confirmation.value)
