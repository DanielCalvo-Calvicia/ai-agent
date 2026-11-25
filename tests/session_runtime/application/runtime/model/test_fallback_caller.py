"""T-10.5: the next models of the list after a lack of capacity, and only then (ADR-014; the cases of `old/tests/test_fallback.py`)."""
import pytest

from engine.application.dtos.outbound.llm import Message, Request, Role, SelectedModel
from session_runtime.application.runtime.model.fallback_caller import FallbackCaller
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.selected_model import get_selected_model
from tests.application.fakes import ScriptedLLM, model_over
from tests.application.engine.llm.helpers import FAST, SLOW, THIRD, HttpError, Timeout, answer

CHOSEN, SECOND, THIRD_MODEL = (get_selected_model(model) for model in (FAST, SLOW, THIRD))
REQUEST = Request(
    intent=Intent.of("information_request"),
    model=CHOSEN,
    system_prompt=None,
    message=Message.of(Role.USER, "hi"),
)


@pytest.mark.parametrize(
    "failure",
    [HttpError(429), HttpError(500), HttpError(503), Timeout(), ConnectionError("down")],
)
def test_after_a_lack_of_capacity_the_first_fallback_that_answers_is_used(failure):
    llm = ScriptedLLM(answer("from the second"))
    fallback_outcome = FallbackCaller(model_over(llm)).ask(
        REQUEST,
        None,
        CHOSEN,
        [SECOND, THIRD_MODEL],
        failure,
        "step",
        1,
    )
    assert fallback_outcome[0].response.text == "from the second" and fallback_outcome[1] == SECOND and [sent_request.model for sent_request in llm.requests] == [SECOND]


@pytest.mark.parametrize(
    "failure",
    [
        None,
        HttpError(400),
        HttpError(401),
        HttpError(404),
        ValueError("bad"),
        InvalidValue("refused"),
        RuntimeError("x"),
    ],
)
def test_any_other_failure_never_goes_to_another_model(failure):
    llm = ScriptedLLM(answer())
    assert FallbackCaller(model_over(llm)).ask(
        REQUEST,
        None,
        CHOSEN,
        [SECOND],
        failure,
        "step",
        1,
    ) is None and llm.requests == []


def test_each_fallback_is_tried_once_in_order_and_the_first_that_answers_ends_it():
    llm = ScriptedLLM(
        HttpError(503),
        answer("third"),
    )
    fallback_outcome = FallbackCaller(model_over(llm)).ask(
        REQUEST,
        None,
        CHOSEN,
        [SECOND, THIRD_MODEL],
        HttpError(429),
        "step",
        1,
    )
    assert fallback_outcome[0].response.text == "third" and fallback_outcome[1] == THIRD_MODEL and [sent_request.model for sent_request in llm.requests] == [
        SECOND,
        THIRD_MODEL,
    ]


def test_a_fallback_that_is_not_a_response_or_fails_with_anything_is_skipped():
    llm = ScriptedLLM(
        "text",
        RuntimeError("boom"),
        answer("last"),
    )
    fallback_outcome = FallbackCaller(model_over(llm)).ask(
        REQUEST,
        None,
        CHOSEN,
        [SECOND, THIRD_MODEL, SECOND],
        HttpError(429),
        "step",
        1,
    )
    assert fallback_outcome[0].response.text == "last" and len(llm.requests) == 3


def test_when_every_fallback_fails_there_is_no_answer():
    llm = ScriptedLLM(
        HttpError(503),
        Timeout(),
    )
    assert FallbackCaller(model_over(llm)).ask(
        REQUEST,
        None,
        CHOSEN,
        [SECOND, THIRD_MODEL],
        HttpError(429),
        "step",
        1,
    ) is None and len(llm.requests) == 2


def test_the_chosen_model_is_never_its_own_fallback():
    llm = ScriptedLLM(answer())
    assert FallbackCaller(model_over(llm)).ask(
        REQUEST,
        None,
        CHOSEN,
        [CHOSEN],
        HttpError(429),
        "step",
        1,
    ) is None and llm.requests == []


def test_a_fallback_model_sees_the_same_request_and_the_same_tools_with_only_the_model_changed():
    llm = ScriptedLLM(answer())
    tools = object()
    FallbackCaller(model_over(llm)).ask(
        REQUEST,
        tools,
        CHOSEN,
        [SECOND],
        HttpError(429),
        "step",
        1,
    )
    sent = llm.requests[0]
    assert sent.model == SECOND and sent.message == REQUEST.message and sent.system_prompt == REQUEST.system_prompt and sent.intent == REQUEST.intent
    assert llm.tools_given == [tools] and REQUEST.model == CHOSEN


def test_no_fallbacks_is_no_answer():
    assert FallbackCaller(model_over(ScriptedLLM())).ask(
        REQUEST,
        None,
        CHOSEN,
        [],
        HttpError(429),
        "step",
        1,
    ) is None
