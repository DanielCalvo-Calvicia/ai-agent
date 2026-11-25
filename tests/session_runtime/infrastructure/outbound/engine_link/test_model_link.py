"""T-12.16: the runtime asks ONE call to ONE model through its model port; the engine's model door answers and the request reaches the model whole."""
import dataclasses

import pytest

from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.selected_model import get_selected_model
from engine.domain.base_objects.llm.request.message.message import Message
from engine.domain.base_objects.llm.request.message.value_objects.role import Role
from engine.domain.base_objects.llm.request.reasoning.reasoning import ReasoningConfig
from engine.domain.base_objects.llm.request.request import Request
from engine.domain.base_objects.llm.request.response_format.response_format import ResponseFormat
from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from engine.domain.base_objects.llm.request.top_p.top_p import TopP
from session_runtime.application.dtos.outbound.model.model_answer_dto import ModelAnswerDTO
from session_runtime.application.mappers.outbound.model.model_request_mapper import model_request_of
from tests.application.engine.llm.helpers import FAST, HttpError, answer
from tests.application.fakes import ScriptedLLM, model_over


def _request() -> Request:
    request = Request.for_step(
        Intent.of("information_request", ("clarification_request",), 0.75),
        get_selected_model(FAST),
        Message.of(Role.SYSTEM, "the rules"),
        Message.of(Role.USER, "what the user said"),
        ResponseFormat.of("a_format", {"type": "object"}),
        (ToolDefinition.of("customer_card", "the card", {"type": "object"}, read_only=True),),
    )
    return dataclasses.replace(
        request,
        seed=3,
        top_p=TopP(0.5),
        reasoning=ReasoningConfig.of("low"),
    )


def test_the_request_reaches_the_engine_model_whole():
    llm = ScriptedLLM(answer("hi"))
    request = _request()
    model_over(llm).ask(
        model_request_of(request),
        None,
    )
    assert llm.requests == [request]


def test_a_step_request_with_no_system_prompt_and_no_format_reaches_it_as_it_was():
    llm = ScriptedLLM(answer("hi"))
    request = dataclasses.replace(
        _request(),
        system_prompt=None,
        response_format=None,
        tools=(),
        seed=None,
        top_p=None,
        reasoning=None,
    )
    model_over(llm).ask(
        model_request_of(request),
        None,
    )
    assert llm.requests == [request]


def test_the_answer_is_the_runtimes_own_plain_data_with_the_tokens_and_the_model():
    llm = ScriptedLLM(answer("hello", 7, 3, 10))
    model_answer = model_over(llm).ask(
        model_request_of(_request()),
        None,
    )
    assert isinstance(
        model_answer,
        ModelAnswerDTO,
    ) and model_answer.text == "hello" and model_answer.raw is None
    assert (
        model_answer.prompt_tokens,
        model_answer.completion_tokens,
        model_answer.total_tokens,
    ) == (
        7,
        3,
        10,
    )


def test_the_tools_of_the_step_go_with_the_call():
    llm = ScriptedLLM(answer("hi"))
    tools = object()
    model_over(llm).ask(
        model_request_of(_request()),
        tools,
    )
    assert llm.tools_given == [tools]


def test_the_error_of_the_provider_comes_back_as_it_came_so_the_rules_of_the_runtime_read_it():
    llm = ScriptedLLM(HttpError(503))
    with pytest.raises(HttpError) as raised:
        model_over(llm).ask(
            model_request_of(_request()),
            None,
        )
    assert raised.value.status_code == 503 and len(llm.requests) == 1


def test_a_model_nobody_knows_is_refused_before_any_call():
    llm = ScriptedLLM(answer("hi"))
    unknown = dataclasses.replace(
        model_request_of(_request()),
        model_id="no-such-model",
    )
    with pytest.raises(Exception):
        model_over(llm).ask(
            unknown,
            None,
        )
    assert llm.requests == []


def test_it_says_whether_a_provider_is_configured():
    assert model_over(ScriptedLLM(available=True)).is_available() is True
    assert model_over(ScriptedLLM(available=False)).is_available() is False
