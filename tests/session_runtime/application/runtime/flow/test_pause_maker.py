"""T-10.8: the run that is kept when a step must ask the user."""
import pytest

from session_runtime.application.runtime.flow.pause_maker import PauseMaker
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind
from session_runtime.domain.base_objects.default_response.action import Action
from session_runtime.domain.base_objects.default_response.next_step import NextStep
from tests.application.engine.flow.helpers import CONFIG


class _Clarifier:
    question: str
    asked: list

    def __init__(self, question="Which customer?"):
        self.question = question
        self.asked = []

    def ask(self, state):
        self.asked.append(state)
        return self.question


def _state(status, items=("the customer code",)):
    return FlowState(
        message="m",
        next_step=NextStep.of(
            status,
            requested_user_input=list(items),
        ),
    )


def test_a_question_for_information_is_kept_with_the_step_the_items_and_the_flow():
    clarifier, state = _Clarifier(), _state("awaiting_user_input")
    flow_result = PauseMaker(clarifier, CONFIG.flows["special"]).make(state, 1, "project_manager")
    run = flow_result.paused
    assert flow_result.reply == "Which customer?" and run.question == "Which customer?" and run.kind is PauseKind.INPUT and run.step_index == 1
    assert run.requested_items == ["the customer code"] and run.flow == "special" and run.state is state and clarifier.asked == [state]


def test_a_question_for_a_yes_or_a_no_is_a_confirmation():
    flow_result = PauseMaker(
        _Clarifier(),
        CONFIG.flows["special"],
    ).make(
        _state("awaiting_confirmation", items=()),
        2,
        "safety_quality_gatekeeper",
    )
    assert flow_result.paused.kind is PauseKind.CONFIRMATION


def test_what_the_user_is_asked_for_includes_what_each_action_needs():
    state = _state("awaiting_user_input")
    state.actions = [Action.of("a1", "d", required_inputs=["the date"])]
    assert PauseMaker(
        _Clarifier(),
        CONFIG.flows["special"],
    ).make(
        state,
        0,
        "triage_specialist",
    ).paused.requested_items == [
        "the customer code",
        "the date",
    ]


def test_a_flow_without_the_hook_cannot_ask():
    flow = Flow.from_dict({"steps": ["draft_writer"], "result_from": "draft_writer"}, "plain")
    with pytest.raises(ConfigError, match="no on_pause hook"):
        PauseMaker(
            _Clarifier(),
            flow,
        ).make(
            _state("awaiting_user_input"),
            0,
            "draft_writer",
        )
