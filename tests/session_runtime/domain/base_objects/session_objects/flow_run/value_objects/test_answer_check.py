"""T-09.6: the verdict on a reply to a question (base_objects/flow/value_objects/answer_check). Ported from `AnswerChecker._fit` of old/application/runtime/flow/pause/answer_check.py."""
import pytest

from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.answer_check import FALLBACK_MESSAGE, Check
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.check_verdict import CheckVerdict
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind

V = CheckVerdict
INPUT, CONFIRMATION = PauseKind.INPUT, PauseKind.CONFIRMATION


class TestCheckVerdict:
    def test_the_five_verdicts(self):
        verdict_values = []
        for verdict in CheckVerdict:
            verdict_values.append(verdict.value)
        assert verdict_values == [
            "answered",
            "confirmed",
            "declined",
            "not_answered",
            "stop",
        ]


class TestFromTheModel:
    def test_it_reads_the_verdict_the_answer_and_the_message(self):
        check = Check.from_model({
            "verdict": "answered",
            "answer": "the left one",
            "message_to_user": "ok",
        })
        assert check == Check(V.ANSWERED, "the left one", "ok")

    @pytest.mark.parametrize(
        "raw",
        [{}, {"verdict": ""}, {"verdict": "maybe"}, {"verdict": None}, {"verdict": 3}],
    )
    def test_a_verdict_that_is_not_one_of_the_five_is_a_reply_that_does_not_answer(self, raw):
        assert Check.from_model(raw).verdict is V.NOT_ANSWERED

    def test_a_missing_answer_or_message_is_empty_not_none(self):
        check = Check.from_model({"verdict": "stop", "answer": None, "message_to_user": None})
        assert check.answer == "" and check.message == ""


class TestFittedToTheQuestion:
    def test_stop_is_stop_whatever_was_asked(self):
        for kind in (INPUT, CONFIRMATION):
            assert Check(V.STOP).fitted_to(kind) == Check(V.STOP)

    def test_an_answer_or_a_yes_to_a_question_for_information_is_the_answer(self):
        assert Check(V.ANSWERED, "left").fitted_to(INPUT) == Check(V.ANSWERED, answer="left")
        assert Check(V.CONFIRMED, "yes").fitted_to(INPUT) == Check(V.ANSWERED, answer="yes")

    def test_an_answer_or_a_yes_to_a_question_for_a_yes_is_a_yes(self):
        assert Check(V.CONFIRMED).fitted_to(CONFIRMATION) == Check(V.CONFIRMED)
        assert Check(V.ANSWERED, "go on").fitted_to(CONFIRMATION) == Check(V.CONFIRMED)

    def test_a_no_means_something_only_to_a_question_for_a_yes(self):
        assert Check(V.DECLINED).fitted_to(CONFIRMATION) == Check(V.DECLINED)
        fitted = Check(V.DECLINED).fitted_to(INPUT)
        assert fitted.verdict is V.NOT_ANSWERED and fitted.message == FALLBACK_MESSAGE

    def test_a_reply_that_does_not_answer_keeps_the_message_of_the_model_or_says_the_fallback(self):
        assert Check(
            V.NOT_ANSWERED,
            message="Which arm?",
        ).fitted_to(INPUT) == Check(
            V.NOT_ANSWERED,
            message="Which arm?",
        )
        assert Check(V.NOT_ANSWERED).fitted_to(CONFIRMATION) == Check(
            V.NOT_ANSWERED,
            message=FALLBACK_MESSAGE,
        )

    def test_the_fallback_text_is_the_old_one(self):
        assert FALLBACK_MESSAGE == "I did not understand your reply. Could you answer my question, or tell me to stop?"
