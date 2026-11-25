"""T-09.9: what went wrong during a message (operations/failure). Ported from `TestClassify`, `TestApology` and the retry rules of old/tests/test_failures.py, and from
`capacity_problem`, `daily_quota_used_up` and `wait_before_retry` of old/application/support/llm/failure.py. The settings (`AI_AGENT_MAX_ATTEMPTS`,
`AI_AGENT_RETRY_WAIT_SECONDS`) and the retries of a call are the application's; here are the rules they use."""
import json

import pytest

from session_runtime.domain.operations.failure.agent_failure import AgentFailure, apology_for_unexpected
from session_runtime.domain.operations.failure.apology import EXPLANATIONS, STEP_ACTIVITIES, UNKNOWN_SESSION_APOLOGY, apology, explanation_of, kind_of
from engine.domain.operations.failure.classify_failure import classify_failure
from engine.domain.operations.failure.failure_kind import FailureKind
from session_runtime.domain.operations.failure.retry_rules import capacity_problem, daily_quota_used_up, seconds_to_wait, worth_retrying


class HttpError(Exception):
    status_code: int

    def __init__(self, status_code, text=None):
        super().__init__(text or f"http {status_code} with secret-looking body sk-123")
        self.status_code = status_code


class APIConnectionError(Exception):
    pass


class ReadTimeout(Exception):
    pass


class TestClassify:
    @pytest.mark.parametrize(
        "error, kind",
        [
            (HttpError(429), "rate_limit"),
            (HttpError(401), "auth"),
            (HttpError(403), "auth"),
            (HttpError(404), "not_found"),
            (HttpError(400), "bad_request"),
            (APIConnectionError("x"), "connection"),
            (ConnectionError("x"), "connection"),
            (OSError("x"), "connection"),
            (ReadTimeout("x"), "timeout"),
            (json.JSONDecodeError("bad", "doc", 0), "bad_answer"),
            (ValueError("domain must be one of"), "bad_answer"),
            (KeyError("prompt_tokens"), "bad_answer"),
            (TypeError("x"), "bad_answer"),
            (RuntimeError("?"), "unknown"),
            (HttpError(500), "unknown"),
        ],
    )
    def test_category(self, error, kind):
        assert classify_failure(error) is FailureKind(kind)

    def test_the_status_beats_the_name(self):
        class TimeoutLike(Exception):
            status_code = 429
        assert classify_failure(TimeoutLike()) is FailureKind.RATE_LIMIT

    def test_the_kinds_are_the_nine_of_the_apologies(self):
        assert [failure_kind.value for failure_kind in FailureKind] == [
            "connection",
            "timeout",
            "rate_limit",
            "auth",
            "not_found",
            "bad_request",
            "bad_answer",
            "reported_error",
            "unknown",
        ]
        assert set(EXPLANATIONS) == set(FailureKind)


class TestRetryRules:
    @pytest.mark.parametrize(
        "status, retry",
        [
            (400, False),
            (401, False),
            (403, False),
            (404, False),
            (429, True),
            (500, True),
            (None, True),
        ],
    )
    def test_only_errors_that_can_get_better_are_retried(self, status, retry):
        error = HttpError(status) if status else RuntimeError("x")
        assert worth_retrying(error) is retry

    @pytest.mark.parametrize(
        "error, capacity",
        [
            (HttpError(429), True),
            (HttpError(500), True),
            (HttpError(503), True),
            (ReadTimeout("x"), True),
            (APIConnectionError("x"), True),
            (HttpError(400), False),
            (HttpError(401), False),
            (HttpError(404), False),
            (RuntimeError("x"), False),
            (ValueError("x"), False),
        ],
    )
    def test_a_lack_of_capacity_is_a_429_a_5xx_a_timeout_or_no_connection(self, error, capacity):
        assert capacity_problem(error) is capacity

    @pytest.mark.parametrize(
        "error, used_up",
        [
            (HttpError(429, "Quota exceeded: requests per day"), True),
            (HttpError(429, "GenerateRequestsPerDayPerProjectPerModel"), True),
            (HttpError(429, "Too many requests per minute"), False),
            (HttpError(500, "requests per day"), False),
            (RuntimeError("requests per day"), False),
        ],
    )
    def test_a_daily_quota_is_a_429_that_says_the_day_is_gone(self, error, used_up):
        assert daily_quota_used_up(error) is used_up

    def test_the_wait_doubles_on_every_try_up_to_eight_times_the_base(self):
        error = HttpError(429)
        assert [seconds_to_wait(
            attempt,
            error,
            1.0,
        ) for attempt in range(
            1,
            7,
        )] == [
            1.0,
            2.0,
            4.0,
            8.0,
            8.0,
            8.0,
        ]
        assert seconds_to_wait(2, error, 0.5) == 1.0

    def test_there_is_no_wait_for_an_error_that_is_not_a_lack_of_capacity_or_when_the_base_is_zero(self):
        assert seconds_to_wait(
            1,
            HttpError(400),
            1.0,
        ) == 0.0 and seconds_to_wait(
            1,
            RuntimeError("x"),
            1.0,
        ) == 0.0
        assert seconds_to_wait(
            1,
            HttpError(429),
            0,
        ) == 0.0 and seconds_to_wait(
            3,
            HttpError(429),
            -1.0,
        ) == 0.0


class TestApology:
    def test_it_says_what_happened_why_and_when(self):
        text = apology(FailureKind.CONNECTION, "project_manager")
        assert text.startswith("Sorry")
        assert "What happened: I could not reach the language model service while planning the steps." in text
        assert "Why: the network or the service is down." in text

    def test_it_is_the_old_sentence_word_for_word(self):
        assert apology(
            "timeout",
            "draft_writer",
        ) == ("Sorry, I could not finish your request. What happened: the language model service took too long to answer "
                                                       "while writing the answer. Why: it may be overloaded. Please try again in a moment.")

    def test_a_step_with_no_sentence_or_no_step_leaves_the_when_out(self):
        for step in (None, "tool_selector", "nonsense"):
            assert " while " not in apology("auth", step)

    def test_every_kind_has_an_explanation_and_an_apology(self):
        for kind in FailureKind:
            assert "What happened:" in apology(kind) and "Why:" in apology(kind) and explanation_of(kind).endswith(").")

    def test_a_kind_can_be_given_as_text_and_anything_else_is_unknown(self):
        assert kind_of("timeout") is FailureKind.TIMEOUT and kind_of(FailureKind.AUTH) is FailureKind.AUTH
        for bad in ("nonsense", None, 3, ""):
            assert kind_of(bad) is FailureKind.UNKNOWN
        assert apology("nonsense") == apology(FailureKind.UNKNOWN)

    def test_the_explanation_starts_with_a_capital_and_says_why(self):
        assert explanation_of("rate_limit") == "The language model service refused more requests for now (the request limit or quota was reached)."

    def test_the_activities_are_those_of_the_old_phases_by_step_name(self):
        assert STEP_ACTIVITIES == {
            "triage_specialist": "understanding your request",
            "project_manager": "planning the steps",
            "safety_quality_gatekeeper": "checking that the plan is safe",
            "cognitive_worker": "working on a step",
            "mcp_operator": "using a tool",
            "data_engineer": "cleaning a tool result",
            "draft_writer": "writing the answer",
            "editor_in_chief": "polishing the answer",
            "answer_checker": "reading your answer",
            "motion_planner": "working out the movement",
            "user_clarification": "writing a question for you",
        }

    def test_the_apology_for_a_session_that_does_not_exist(self):
        assert UNKNOWN_SESSION_APOLOGY.startswith("Sorry, I could not find this conversation.") and "start a new session" in UNKNOWN_SESSION_APOLOGY


class TestAgentFailure:
    def test_it_carries_the_kind_the_step_and_the_cause(self):
        cause = HttpError(401)
        failure = AgentFailure(FailureKind.AUTH, "triage_specialist", cause)
        assert failure.kind is FailureKind.AUTH and failure.step == "triage_specialist" and failure.cause is cause
        assert str(failure) == "auth while understanding your request: HttpError"

    def test_without_a_step_it_says_working(self):
        assert str(AgentFailure(FailureKind.TIMEOUT)) == "timeout while working"
        assert str(AgentFailure("timeout", "ghost")) == "timeout while working"

    def test_an_unknown_category_falls_back_to_unknown(self):
        assert AgentFailure("nonsense").kind is FailureKind.UNKNOWN

    def test_raw_error_text_is_never_included(self):
        failure = AgentFailure(
            FailureKind.AUTH,
            "triage_specialist",
            HttpError(401),
        )
        for text in (failure.apology(), failure.explanation(), str(failure)):
            assert "sk-123" not in text

    def test_it_apologises_in_its_own_words(self):
        failure = AgentFailure(FailureKind.TIMEOUT, "cognitive_worker")
        assert failure.apology() == apology(
            FailureKind.TIMEOUT,
            "cognitive_worker",
        ) and "while working on a step" in failure.apology()
        assert failure.explanation() == explanation_of(FailureKind.TIMEOUT)

    def test_an_unexpected_error_gets_the_general_apology(self):
        assert "something unexpected" in apology_for_unexpected(RuntimeError("boom"))

    def test_an_agent_failure_gets_its_own_apology(self):
        assert "took too long" in apology_for_unexpected(AgentFailure(
            FailureKind.TIMEOUT,
            "cognitive_worker",
        ))

    def test_it_can_be_raised_and_caught_as_an_exception(self):
        with pytest.raises(AgentFailure) as caught:
            raise AgentFailure(FailureKind.BAD_ANSWER, "project_manager")
        assert caught.value.kind is FailureKind.BAD_ANSWER
