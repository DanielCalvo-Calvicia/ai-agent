"""T-10.5: the call of a step with everything around it: retries, then fallback, the record, the time and the failure
(the cases of `old/tests/test_failures.py`, `test_fallback.py` and `test_duration_ms.py` about `PhaseRunner.send`)."""
import pytest

from engine.application.dtos.outbound.llm import Message, Request, Role, SelectedModel
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.selected_model import get_selected_model
from session_runtime.domain.operations.failure.agent_failure import AgentFailure
from engine.domain.operations.failure.failure_kind import FailureKind
from tests.application.fakes import FakeSettings, ScriptedLLM, model_over
from tests.application.engine.llm.helpers import FAST, SLOW, THIRD, Chain, HttpError, Timeout, answer

CHOSEN, SECOND, THIRD_MODEL = (get_selected_model(model) for model in (FAST, SLOW, THIRD))
REQUEST = Request(
    intent=Intent.of("information_request"),
    model=CHOSEN,
    system_prompt=Message.of(Role.SYSTEM, "rules"),
    message=Message.of(Role.USER, "hi"),
)


class _TimedLLM(ScriptedLLM):
    """Each call takes `seconds` of the fake clock, so the time of a step can be proved without waiting."""

    _holder: object
    _seconds: float

    def __init__(self, clock_holder, seconds, *script):
        super().__init__(*script)
        self._holder = clock_holder
        self._seconds = seconds

    def ask(self, request, tools=None):
        self._holder.clock.advance(self._seconds)
        return super().ask(request, tools)


def _send(chain, fallbacks=(), action_id=None, tools=None):
    return chain.caller.send(REQUEST, "project_manager", 2, CHOSEN, fallbacks, action_id, tools)


def test_a_good_answer_is_returned_and_recorded_with_the_chosen_model():
    chain = Chain(ScriptedLLM(answer("fine", 10, 5, 15)))
    assert _send(chain, action_id="a1").text == "fine"
    (record,) = chain.metrics.request_log
    assert (
        record.model,
        record.phase_name,
        record.phase_id,
        record.action_id,
        record.profile,
        record.flow,
        record.client,
    ) == (
        FAST,
        "project_manager",
        2,
        "a1",
        "p",
        "f",
        "c",
    )


def test_the_tools_of_the_call_are_given_to_the_model():
    tools = object()
    chain = Chain(ScriptedLLM(answer()))
    _send(chain, tools=tools)
    assert chain.llm.tools_given == [tools]


def test_a_failure_that_gets_better_is_retried_and_only_the_good_call_is_recorded():
    chain = Chain(ScriptedLLM(
        HttpError(503),
        answer("second try"),
    ))
    assert _send(
        chain,
        [SECOND],
    ).text == "second try" and len(chain.llm.requests) == 2 and len(chain.metrics.request_log) == 1
    assert chain.metrics.request_log[0].model == FAST and chain.clock.sleeps == [1.0]


def test_after_the_tries_a_lack_of_capacity_goes_to_the_fallback_and_the_record_names_the_model_that_answered():
    chain = Chain(ScriptedLLM(
        HttpError(503),
        HttpError(503),
        HttpError(503),
        answer("from the fallback"),
    ))
    assert _send(chain, [SECOND, THIRD_MODEL]).text == "from the fallback"
    assert [request.model for request in chain.llm.requests] == [CHOSEN, CHOSEN, CHOSEN, SECOND]
    assert [request_record.model for request_record in chain.metrics.request_log] == [SLOW]


def test_every_model_out_of_capacity_is_an_agent_failure_that_says_what_happened_to_the_chosen_one():
    chain = Chain(ScriptedLLM(
        *[HttpError(429)] * 3,
        HttpError(503),
        Timeout(),
    ))
    with pytest.raises(AgentFailure) as raised:
        _send(chain, [SECOND, THIRD_MODEL])
    failure = raised.value
    assert failure.kind is FailureKind.RATE_LIMIT and failure.step == "project_manager" and isinstance(
        failure.cause,
        HttpError,
    ) and failure.cause.status_code == 429
    assert chain.metrics.request_log == [] and "while planning the steps" in failure.apology()


def test_an_error_that_is_not_a_lack_of_capacity_never_reaches_the_fallback():
    chain = Chain(ScriptedLLM(HttpError(401)))
    with pytest.raises(AgentFailure) as raised:
        _send(chain, [SECOND])
    assert raised.value.kind is FailureKind.AUTH and len(chain.llm.requests) == 1


def test_an_answer_the_domain_refuses_is_retried_then_fails_as_a_bad_answer_and_never_goes_to_the_fallback():
    refusal = InvalidValue("The PrimaryIntent 'other' is not one of the six")
    chain = Chain(ScriptedLLM(
        refusal,
        refusal,
        refusal,
        answer("never asked"),
    ))
    with pytest.raises(AgentFailure) as raised:
        _send(chain, [SECOND])
    assert raised.value.kind is FailureKind.BAD_ANSWER and len(chain.llm.requests) == 3 and chain.llm.script and chain.metrics.request_log == []


def test_the_apology_of_a_failure_never_holds_the_text_of_the_error():
    chain = Chain(ScriptedLLM(*[RuntimeError("the secret api key is sk-123")] * 3))
    with pytest.raises(AgentFailure) as raised:
        _send(chain)
    assert "sk-123" not in raised.value.apology() and "sk-123" not in str(raised.value)


def test_the_duration_is_the_whole_step_with_its_retries_waits_and_fallback():
    chain = Chain(None)
    llm = _TimedLLM(
        chain,
        2.0,
        HttpError(503),
        HttpError(503),
        HttpError(503),
        answer("late"),
    )
    chain.llm = llm
    chain.retrying._model = model_over(llm)
    chain.model_caller._fallback._model = model_over(llm)
    _send(chain, [SECOND])
    # 4 calls of 2 s and the waits of 1 s and 2 s between the three tries
    assert chain.metrics.request_log[0].duration_ms == 11000
    _, _, _, details = chain.reporter.reports[0]
    assert details.ended_ns - details.started_ns == 11_000_000_000


def test_a_call_with_no_retry_is_timed_too():
    chain = Chain(None)
    llm = _TimedLLM(
        chain,
        0.25,
        answer("quick"),
    )
    chain.retrying._model = model_over(llm)
    _send(chain)
    assert chain.metrics.request_log[0].duration_ms == 250


def test_a_failed_step_logs_how_long_it_tried_and_never_a_text(monkeypatch):
    from session_runtime.application.runtime.model import model_caller
    lines = []

    class _Logger:
        def warning(self, message, **fields):
            lines.append((message, fields))

    monkeypatch.setattr(
        model_caller,
        "logger",
        _Logger(),
    )
    chain = Chain(ScriptedLLM(HttpError(404, "the model gpt-x does not exist")))
    with pytest.raises(AgentFailure):
        _send(chain)
    assert lines == [(
        "LLM step failed",
        {
            "step": "project_manager",
            "phase_id": 2,
            "model": FAST,
            "error_type": "HttpError",
            "duration_ms": 0,
        },
    )]


def test_one_attempt_in_the_settings_means_one_call_per_model():
    chain = Chain(
        ScriptedLLM(
            HttpError(503),
            answer("second model"),
        ),
        settings=FakeSettings({"AI_AGENT_MAX_ATTEMPTS": "1", "AI_AGENT_RETRY_WAIT_SECONDS": "0"}),
    )
    assert _send(
        chain,
        [SECOND],
    ).text == "second model" and [sent_request.model for sent_request in chain.llm.requests] == [
        CHOSEN,
        SECOND,
    ]


def test_the_gateway_caller_records_nothing_and_gives_back_the_answer_the_model_and_the_time():
    chain = Chain(_TimedLLM(None, 0, ))
    chain.llm = _TimedLLM(
        chain,
        2,
        answer("fine"),
    )
    chain.model_caller._retrying._model = model_over(chain.llm)
    given = chain.model_caller.send(REQUEST, "project_manager", 2, CHOSEN)
    assert given.response.text == "fine" and given.answered_by == CHOSEN and given.duration_ms == 2000 and given.ended_ns > given.started_ns
    assert chain.metrics.request_log == []                                   # recording is the job of `RecordingModelCaller`


def test_the_recording_caller_asks_the_gateway_and_writes_the_call_down_once():
    chain = Chain(ScriptedLLM(answer("fine", 10, 5, 15)))
    assert chain.caller.send(REQUEST, "project_manager", 2, CHOSEN, (), "a1").text == "fine"
    (record,) = chain.metrics.request_log
    assert (record.phase_name, record.action_id, record.model) == ("project_manager", "a1", FAST)
