"""The model door: a call as plain data becomes the request of the engine, and what came back becomes plain data again."""
from engine.application.dtos.inbound.model_call.model_call_request_dto import ModelCallRequestDTO
from engine.application.dtos.inbound.model_call.model_call_response_dto import ModelCallResponseDTO
from engine.application.dtos.outbound.llm import GenericResponse, Message, Request, Role, ToolDefinition
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.selected_model import get_selected_model
from engine.domain.base_objects.llm.request.max_tokens.max_tokens import MaxTokens
from engine.domain.base_objects.llm.request.reasoning.reasoning import ReasoningConfig
from engine.domain.base_objects.llm.request.response_format.response_format import ResponseFormat
from engine.domain.base_objects.llm.request.temperature.temperature import Temperature
from engine.domain.base_objects.llm.request.top_p.top_p import TopP


def request_of(call: ModelCallRequestDTO) -> Request:
    """The request of the engine for a call as plain data. The domain refuses what it cannot use (an unknown model, an empty message, a temperature out of range): the error is the
    caller's to see."""
    system_prompt = None
    if call.system_prompt is not None:
        system_prompt = Message.of(Role.SYSTEM, call.system_prompt)
    response_format = None
    if call.response_format_name is not None:
        response_format = ResponseFormat.of(
            call.response_format_name,
            call.response_format_schema or {},
        )
    top_p = None
    if call.top_p is not None:
        top_p = TopP(call.top_p)
    reasoning = None
    if call.reasoning_effort is not None:
        reasoning = ReasoningConfig.of(call.reasoning_effort)
    tools = []
    for tool in call.tools:
        tools.append(
            ToolDefinition.of(
                tool.name,
                tool.description,
                tool.parameters,
                read_only=tool.read_only,
            )
        )
    return Request(
        intent=Intent.of(
            call.intent_primary,
            call.intent_secondary,
            call.intent_confidence,
        ),
        model=get_selected_model(call.model_id),
        system_prompt=system_prompt,
        message=Message.of(Role.USER, call.message),
        reasoning=reasoning,
        temperature=Temperature(call.temperature),
        top_p=top_p,
        seed=call.seed,
        max_tokens=MaxTokens(call.max_tokens),
        response_format=response_format,
        tools=tuple(tools),
    )


def model_call_response_of(generic: GenericResponse) -> ModelCallResponseDTO:
    """What one call gave back, as plain data."""
    prompt_tokens = 0
    completion_tokens = 0
    total_tokens = 0
    if generic.tokens_usage is not None:
        prompt_tokens = generic.tokens_usage.prompt_tokens
        completion_tokens = generic.tokens_usage.completion_tokens
        total_tokens = generic.tokens_usage.total_tokens
    model = ""
    provider = ""
    duration_ms = 0
    finish_reason = None
    if generic.metadata is not None:
        model = generic.metadata.model
        provider = generic.metadata.provider
        duration_ms = generic.metadata.duration_ms
        finish_reason = generic.metadata.finish_reason
    raw = None
    if generic.raw is not None:
        raw = dict(generic.raw)
    return ModelCallResponseDTO(
        text=generic.text,
        raw=raw,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        model=model,
        provider=provider,
        duration_ms=duration_ms,
        finish_reason=finish_reason,
    )
