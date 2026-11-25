"""T-10.5: one model, tried again while it can get better (the cases of `old/tests/test_failures.py` about the retries of a call)."""
from engine.application.dtos.outbound.llm import Message, Request, Role, SelectedModel
from session_runtime.application.runtime.model.retry_wait import RetryWait
from session_runtime.application.runtime.model.retrying_caller import RetryingCaller
from engine.application.services.settings.agent_settings import AgentSettings
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.known_models import GoogleModels
from tests.application.fakes import FakeClock, FakeSettings, ScriptedLLM
from tests.application.engine.llm.helpers import HttpError, Timeout, answer
from tests.application.fakes.model_over import model_over

REQUEST = Request(
    intent=Intent.of("information_request"),
    model=SelectedModel(GoogleModels.GEMINI_3_1_FLASH_LITE),
    system_prompt=None,
    message=Message.of(Role.USER, "hi"),
)


def _caller(llm, attempts="3", wait="1"):
    clock = FakeClock()
    settings = AgentSettings(FakeSettings({
        "AI_AGENT_MAX_ATTEMPTS": attempts,
        "AI_AGENT_RETRY_WAIT_SECONDS": wait,
    }))
    return RetryingCaller(
        model_over(llm),
        settings,
        RetryWait(settings, clock),
    ), clock


def test_a_good_answer_is_one_call_and_no_wait():
    llm = ScriptedLLM(answer("fine"))
    caller, clock = _caller(llm)
    model_response, failure = caller.ask(REQUEST, None, "step", 1)
    assert model_response.response.text == "fine" and failure is None and len(llm.requests) == 1 and clock.sleeps == []


def test_the_request_and_the_tools_of_the_call_reach_the_model():
    llm = ScriptedLLM(answer())
    tools = object()
    _caller(llm)[0].ask(REQUEST, tools, "step", 1)
    assert llm.requests == [REQUEST] and llm.tools_given == [tools]


def test_a_failure_that_can_get_better_is_tried_again_up_to_the_attempts_and_waits_after_a_lack_of_capacity():
    llm = ScriptedLLM(
        HttpError(503),
        HttpError(429),
        answer("third time"),
    )
    caller, clock = _caller(llm)
    model_response, failure = caller.ask(REQUEST, None, "step", 1)
    assert model_response.response.text == "third time" and failure is None and len(llm.requests) == 3 and clock.sleeps == [
        1.0,
        2.0,
    ]


def test_after_the_attempts_the_last_error_comes_back_and_the_model_is_not_asked_more():
    llm = ScriptedLLM(
        HttpError(503, "one"),
        HttpError(503, "two"),
        HttpError(503, "three"),
    )
    model_response, failure = _caller(llm)[0].ask(REQUEST, None, "step", 1)
    assert model_response is None and str(failure) == "three" and len(llm.requests) == 3


def test_an_error_that_cannot_get_better_is_not_asked_again():
    for status in (400, 401, 403, 404):
        llm = ScriptedLLM(
            HttpError(status),
            answer(),
        )
        model_response, failure = _caller(llm)[0].ask(REQUEST, None, "step", 1)
        assert model_response is None and failure.status_code == status and len(llm.requests) == 1, status


def test_a_daily_quota_that_is_gone_is_not_waited_for_or_asked_again():
    llm = ScriptedLLM(
        HttpError(429, "Quota exceeded: GenerateRequestsPerDay"),
        answer(),
    )
    caller, clock = _caller(llm)
    model_response, failure = caller.ask(REQUEST, None, "step", 1)
    assert model_response is None and failure.status_code == 429 and len(llm.requests) == 1 and clock.sleeps == []


def test_a_quota_of_the_minute_is_waited_for_and_tried_again():
    llm = ScriptedLLM(
        HttpError(429, "too many requests per minute"),
        answer("ok"),
    )
    model_response, _ = _caller(llm)[0].ask(REQUEST, None, "step", 1)
    assert model_response.response.text == "ok"


def test_an_answer_the_domain_refuses_is_retried_like_any_other_and_then_fails_with_no_wait():
    refusal = InvalidValue("The PrimaryIntent 'other' is not one of the six")
    llm = ScriptedLLM(refusal, refusal, refusal)
    caller, clock = _caller(llm)
    model_response, failure = caller.ask(REQUEST, None, "step", 1)
    assert model_response is None and failure is refusal and len(llm.requests) == 3 and clock.sleeps == []


def test_an_answer_the_domain_refuses_and_then_a_good_one_is_the_good_one():
    llm = ScriptedLLM(
        InvalidValue("bad"),
        answer("good"),
    )
    assert _caller(llm)[0].ask(REQUEST, None, "step", 1)[0].response.text == "good"


def test_a_model_that_answers_something_that_is_not_a_response_is_a_failure_that_is_retried():
    llm = ScriptedLLM(
        "just text",
        answer("fine"),
    )
    model_response, _ = _caller(llm)[0].ask(REQUEST, None, "step", 1)
    assert model_response.response.text == "fine" and len(llm.requests) == 2


def test_the_number_of_attempts_is_the_setting_and_one_means_no_retry():
    llm = ScriptedLLM(
        Timeout(),
        answer(),
    )
    model_response, failure = _caller(llm, attempts="1")[0].ask(REQUEST, None, "step", 1)
    assert model_response is None and isinstance(failure, Timeout) and len(llm.requests) == 1
