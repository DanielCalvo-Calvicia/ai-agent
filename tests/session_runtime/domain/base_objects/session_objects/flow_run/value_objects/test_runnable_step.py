"""T-10.6: a step ready to run; the rule that stops a flow after it is `pause_condition_holds` (T-12.11), tested with the operations of the flow."""
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.runnable_step import RunnableStep
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.flow.value_objects.pause_condition_name import PauseConditionName


def _do_nothing(state):
    return None


def _set_message_after(state):
    setattr(state, "message", "after")


def test_a_step_with_no_condition_has_none_and_keeps_its_defaults():
    step = RunnableStep("s", _do_nothing)
    assert step.pause_if is None and step.retry_on_status is False and step.step_id is None


def test_a_step_keeps_the_condition_the_flow_file_gave_it():
    step = RunnableStep("s", _do_nothing, PauseConditionName.NEEDS_USER_INPUT, True, 2)
    assert step.pause_if is PauseConditionName.NEEDS_USER_INPUT and step.retry_on_status is True and step.step_id == 2


def test_the_function_runs_on_the_state():
    state = FlowState(message="before")
    RunnableStep(
        "s",
        _set_message_after,
    ).run(state)
    assert state.message == "after"
