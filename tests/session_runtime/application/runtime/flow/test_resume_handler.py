"""T-10.8: the next message of the user while a run waits (the cases of `old/tests/test_resume.py`)."""
import pytest

from session_runtime.application.runtime.flow.resume_handler import ResumeHandler
from session_runtime.application.runtime.messages.messages import DECLINED_TEXT, STOPPED_TEXT
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_result import FlowResult
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from engine.domain.base_objects.flow.flow import Flow
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.answer_check import Check
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.check_verdict import CheckVerdict
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind
from engine.domain.base_objects.llm.request.message import Message
from session_runtime.domain.base_objects.default_response.next_step import NextStep
from session_runtime.domain.base_objects.default_response.safety_and_validation import SafetyAndValidation
from tests.application.engine.flow.helpers import CONFIG


class _Checker:
    check_: Check
    seen: list

    def __init__(self, check):
        self.check_ = check
        self.seen = []

    def check(self, paused, reply):
        self.seen.append((paused, reply))
        return self.check_


def _paused(kind=PauseKind.INPUT, index=1):
    state = FlowState(
        message="m",
        next_step=NextStep.of("awaiting_user_input"),
    )
    state.safety_and_validation = SafetyAndValidation.of(False, True)
    return PausedRun(state, index, kind, "Which customer?", ["customer"], "special")


def _resume(check, paused=None, history=None):
    ran = []
    paused = paused or _paused()
    handler = ResumeHandler(
        _Checker(check),
        CONFIG.flows["special"],
    )

    def run_from(index, state):
        ran.append((index, state))
        return FlowResult("continued")

    flow_result = handler.resume(paused, "the user reply", history or [], run_from)
    return flow_result, ran, paused


def test_stop_ends_the_run_with_the_fixed_sentence_and_runs_nothing():
    flow_result, ran, paused = _resume(Check(CheckVerdict.STOP))
    assert flow_result.reply == STOPPED_TEXT and flow_result.ended_early is True and flow_result.paused is None and ran == []
    assert flow_result.flow == "special" and flow_result.state is paused.state


def test_a_no_to_a_confirmation_ends_the_run():
    flow_result, ran, _ = _resume(
        Check(CheckVerdict.DECLINED),
        _paused(PauseKind.CONFIRMATION),
    )
    assert flow_result.reply == DECLINED_TEXT and flow_result.ended_early is True and ran == []


def test_an_answer_is_added_and_the_step_that_waited_runs_again_with_the_new_history():
    history = [Message.of("user", "earlier")]
    flow_result, ran, paused = _resume(
        Check(CheckVerdict.ANSWERED, answer="Customer C1"),
        history=history,
    )
    assert flow_result.reply == "continued" and ran == [(1, paused.state)]
    assert paused.state.answers == [(
        "Which customer?",
        "Customer C1",
    )] and paused.state.history == history


def test_an_answer_the_checker_did_not_restate_is_the_words_of_the_user():
    _, _, paused = _resume(Check(CheckVerdict.ANSWERED, answer=""))
    assert paused.state.answers == [("Which customer?", "the user reply")]


def test_a_yes_confirms_the_plan_and_goes_on_after_the_step_that_waited():
    flow_result, ran, paused = _resume(
        Check(CheckVerdict.CONFIRMED),
        _paused(PauseKind.CONFIRMATION, index=2),
    )
    assert flow_result.reply == "continued" and ran == [(3, paused.state)]
    assert paused.state.requires_confirmation() is False and paused.state.next_step.status.value == "proceed"


def test_a_reply_that_is_not_an_answer_asks_again_and_keeps_the_same_run_waiting():
    flow_result, ran, paused = _resume(Check(
        CheckVerdict.NOT_ANSWERED,
        message="I still need the customer code.",
    ))
    assert flow_result.reply == "I still need the customer code." and flow_result.paused is paused and ran == [] and paused.state.answers == []
    assert flow_result.flow == "special" and flow_result.state is paused.state


def _run_nothing(index, state):
    return FlowResult("")


def test_a_flow_without_the_hook_cannot_be_resumed():
    flow = Flow.from_dict({"steps": ["draft_writer"], "result_from": "draft_writer"}, "plain")
    with pytest.raises(ConfigError, match="cannot be resumed"):
        ResumeHandler(
            _Checker(Check(CheckVerdict.STOP)),
            flow,
        ).resume(
            _paused(),
            "x",
            [],
            _run_nothing,
        )
