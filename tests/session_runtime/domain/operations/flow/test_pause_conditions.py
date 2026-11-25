"""T-12.11: the rule that stops a flow to ask the user is the runtime's (`pause_condition_holds`); the engine only names the conditions."""
import pytest

from engine.domain.base_objects.flow.value_objects.pause_condition_name import PauseConditionName
from session_runtime.domain.base_objects.default_response.next_step import NextStep
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.operations.flow.pause_conditions import pause_condition_holds


def test_the_flow_stops_when_the_step_asked_the_user_something():
    state = FlowState(
        message="m",
        next_step=NextStep.of("awaiting_user_input"),
    )
    assert pause_condition_holds(PauseConditionName.NEEDS_USER_INPUT, state) is True


@pytest.mark.parametrize(
    "next_step",
    [
        NextStep.of("proceed"),
        None,
    ],
)
def test_the_flow_goes_on_when_no_question_is_left(next_step):
    state = FlowState(message="m", next_step=next_step)
    assert pause_condition_holds(PauseConditionName.NEEDS_USER_INPUT, state) is False


def test_every_name_the_engine_gives_has_a_rule_here():
    state = FlowState(message="m")
    for condition in PauseConditionName:
        assert pause_condition_holds(condition, state) in (True, False)


def test_a_name_without_a_rule_is_refused_not_ignored():
    class Invented:
        value = "invented"

    with pytest.raises(NotImplementedError, match="invented"):
        pause_condition_holds(
            Invented(),
            FlowState(message="m"),
        )
