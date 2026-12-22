"""T-10.8: what the next message of the user is (the cases of `old/tests/test_resume.py` about the check)."""
import json

import pytest

from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.check_verdict import CheckVerdict
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind
from tests.support.flow import ROOT, Run, profile, text, verdict
from tests.support.llm import FAST
from tests.support.flat_resources import RESOURCES_VIEW


def _check(kind, response):
    run = Run(
        profile(),
        response,
    )
    paused = PausedRun(
        FlowState(message="the original request"),
        1,
        kind,
        "Which customer?",
        ["customer"],
        "special",
    )
    return run, run.runner._resume._checker.check(paused, "the user reply")


def test_the_model_is_told_the_question_and_the_reply_and_answers_in_the_checker_format():
    run, _ = _check(
        PauseKind.INPUT,
        verdict("answered", "C1"),
    )
    (request,) = run.llm.requests
    assert json.loads(request.message.content.value) == {
        "kind": "input",
        "question_asked": "Which customer?",
        "requested_items": ["customer"],
        "original_request": "the original request",
        "user_reply": "the user reply",
    }
    assert request.response_format.name.value == "answer_checker_phase9_response_format" and request.model.id == FAST
    assert run.steps_called() == ["answer_checker"] and run.metrics.request_log[0].phase_id == 9
    assert (RESOURCES_VIEW / "prompts" / "9_answer_checker.txt").read_text(encoding="utf-8") in request.system_prompt.content.value


VERDICT_CASES = [
    (PauseKind.INPUT, "answered", CheckVerdict.ANSWERED, "C1"),
    # a yes to a question for information is the answer
    (PauseKind.INPUT, "confirmed", CheckVerdict.ANSWERED, "C1"),
    (PauseKind.CONFIRMATION, "confirmed", CheckVerdict.CONFIRMED, ""),
    # an answer to a yes or no is a yes
    (PauseKind.CONFIRMATION, "answered", CheckVerdict.CONFIRMED, ""),
    (PauseKind.CONFIRMATION, "declined", CheckVerdict.DECLINED, ""),
    # a no means nothing to a question for information
    (PauseKind.INPUT, "declined", CheckVerdict.NOT_ANSWERED, ""),
    (PauseKind.INPUT, "stop", CheckVerdict.STOP, ""),
    (PauseKind.CONFIRMATION, "stop", CheckVerdict.STOP, ""),
    (PauseKind.INPUT, "not_answered", CheckVerdict.NOT_ANSWERED, ""),
]


@pytest.mark.parametrize(
    "kind, said, expected, answer",
    VERDICT_CASES,
)
def test_the_verdict_is_always_one_that_fits_the_kind_of_question(kind, said, expected, answer):
    _, check = _check(
        kind,
        verdict(said, "C1"),
    )
    if expected is CheckVerdict.ANSWERED:
        answer_matches = check.answer == answer
    else:
        answer_matches = True
    assert check.verdict is expected and answer_matches


def test_a_reply_that_is_not_an_answer_carries_what_is_still_needed_or_the_fallback_sentence():
    assert _check(
        PauseKind.INPUT,
        verdict("not_answered", message="I need the code."),
    )[1].message == "I need the code."
    assert _check(
        PauseKind.INPUT,
        verdict("not_answered"),
    )[1].message.startswith("I did not understand your reply")


@pytest.mark.parametrize(
    "response",
    [verdict("maybe"), verdict(""), text("just words"), Response(raw={}, tokens_usage=None)],
)
def test_a_verdict_that_is_not_one_of_the_five_or_no_json_at_all_is_a_reply_that_does_not_answer(response):
    assert _check(PauseKind.INPUT, response)[1].verdict is CheckVerdict.NOT_ANSWERED
