from domain.base_objects.flow.entities.flow_state import FlowState
from domain.base_objects.llm.response.next_step.next_step import NextStep
from domain.base_objects.llm.response.safety_and_validation.safety_and_validation import SafetyAndValidation


def confirm(state: FlowState) -> None:
    """The user agreed: nothing needs confirmation any more and the flow can go on. What was sensitive stays sensitive; the next step is
    `proceed`, ready to execute, with nothing recommended, nothing blocking and nothing asked."""
    sensitive = bool(state.safety_and_validation and state.safety_and_validation.sensitive.value)
    state.safety_and_validation = SafetyAndValidation.of(sensitive, False)
    state.next_step = NextStep.of("proceed", True, "", "", [])
