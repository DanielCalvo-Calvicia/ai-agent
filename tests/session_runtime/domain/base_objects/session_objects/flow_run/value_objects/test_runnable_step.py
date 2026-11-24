"""T-10.6: a step ready to run and the rule that stops a flow after it."""
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.runnable_step import RunnableStep
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.flow.value_objects.pause_condition_name import PauseConditionName
from session_runtime.domain.base_objects.default_response.next_step import NextStep


def _do_nothing(state):
    return None


def _set_message_after(state):
    setattr(state, "message", "after")


def test_a_step_with_no_condition_never_stops_the_flow():
    step = RunnableStep("s", _do_nothing)
    assert step.should_pause(FlowState(
        message="m",
        next_step=NextStep.of("awaiting_user_input"),
    )) is False and step.retry_on_status is False and step.step_id is None


def test_a_step_with_the_condition_stops_the_flow_only_when_it_holds():
    step = RunnableStep("s", _do_nothing, PauseConditionName.NEEDS_USER_INPUT, True, 2)
    assert step.should_pause(FlowState(
        message="m",
        next_step=NextStep.of("awaiting_user_input"),
    )) is True
    assert step.should_pause(FlowState(
        message="m",
        next_step=NextStep.of("proceed"),
    )) is False and step.should_pause(FlowState(message="m")) is False
    assert step.retry_on_status is True and step.step_id == 2


def test_the_function_runs_on_the_state():
    state = FlowState(message="before")
    RunnableStep(
        "s",
        _set_message_after,
    ).run(state)
    assert state.message == "after"
