"""T-10.6: what a step reads and writes when its declaration lists fields (`_plain_input` and `_plain_apply` of the old `declared.py`)."""
from session_runtime.domain.operations.flow.plain_apply import PlainApply
from session_runtime.domain.operations.flow.plain_input import PlainInput
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.step.value_objects.step_read import StepRead
from tests.application.engine.steps.helpers import full_state, response, step


def test_each_field_is_told_under_its_key_and_an_optional_one_that_is_missing_is_none():
    reads = [StepRead.from_entry(entry) for entry in [
        {"user_message": "message"},
        "user_goal",
        "actions?",
    ]]
    state = FlowState(message="hello")
    told = PlainInput(reads)(state)
    assert list(told) == [
        "user_message",
        "user_goal",
        "actions",
    ] and told == {
        "user_message": "hello",
        "user_goal": None,
        "actions": None,
    }


def test_a_field_of_the_state_is_read_at_every_call():
    plain = PlainInput([StepRead.from_entry("message")])
    state = FlowState(message="first")
    assert plain(state) == {"message": "first"}
    state.message = "second"
    assert plain(state) == {"message": "second"}


def test_the_reads_of_every_real_step_name_fields_of_the_state():
    for name in ("draft_writer", "editor_in_chief", "answer_writer"):
        told = PlainInput(step(name).reads)(full_state())
        assert "user_message" in told and told["user_goal"] is not None


def test_a_field_is_written_only_when_the_answer_has_a_value_for_it():
    state = FlowState(message="m")
    PlainApply([
        "user_goal",
        "next_step",
    ])(
        state,
        response(user_goal={"summary": "s", "expected_outcome": "o"}),
    )
    assert state.user_goal.summary.value == "s" and state.next_step is None


def test_with_write_always_the_field_is_written_even_with_no_value():
    state = full_state()
    assert state.next_step is not None
    PlainApply(
        ["next_step", "actions"],
        always=True,
    )(
        state,
        response(user_goal={"summary": "s", "expected_outcome": "o"}),
    )
    assert state.next_step is None and state.actions is None


def test_an_empty_list_does_not_overwrite_unless_always():
    state = full_state()
    PlainApply(["actions"])(
        state,
        response(actions=[]),
    )
    assert len(state.actions) == 1
    PlainApply(["actions"], always=True)(
        state,
        response(actions=[]),
    )
    assert state.actions == []


def test_the_writes_of_the_editor_are_the_goal_and_the_next_step():
    state = FlowState(message="m")
    PlainApply(
        [field.value for field in step("editor_in_chief").writes],
        step("editor_in_chief").write_always,
    )(
        state,
        response(),
    )
    assert state.user_goal is not None and state.next_step is not None and state.actions is None
