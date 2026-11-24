"""T-10.11: the answer of a failure or a refusal (`_failed` and `_refused` of the old service)."""
import pytest

from session_runtime.application.runtime.messages.messages import INVALID_PROFILE, INVALID_REQUEST, PAUSE_NOT_FOUND, PROFILE_MISMATCH, REFUSALS
from session_runtime.application.runtime.messages.helpers.failure_answers import failed_answer, refused_answer


def test_a_failure_says_what_happened_in_words_the_robot_can_say_and_the_reason_apart():
    answer = failed_answer("the technical reason", "Sorry, something went wrong.", "BAD_ANSWER")
    assert (
        answer.success,
        answer.response,
        answer.message,
        answer.error_code,
    ) == (
        False,
        "Sorry, something went wrong.",
        "the technical reason",
        "BAD_ANSWER",
    )
    assert answer.movements == [] and answer.gesture is False and answer.awaiting_user_input is False and answer.pause_id is None


@pytest.mark.parametrize(
    "code",
    [INVALID_PROFILE, PROFILE_MISMATCH, PAUSE_NOT_FOUND, INVALID_REQUEST],
)
def test_a_refusal_has_its_code_its_reason_and_its_apology(code):
    answer = refused_answer(code)
    reason, apology = REFUSALS[code]
    assert (
        answer.success,
        answer.error_code,
        answer.message,
        answer.response,
    ) == (
        False,
        code,
        reason,
        apology,
    )
