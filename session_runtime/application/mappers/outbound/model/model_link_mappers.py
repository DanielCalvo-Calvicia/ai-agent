"""The two ends of the model link: the runtime's request as the engine's call, and the engine's answer as the runtime's own."""
from engine.application.dtos.inbound.model_call.model_call_request_dto import ModelCallRequestDTO
from engine.application.dtos.inbound.model_call.model_call_response_dto import ModelCallResponseDTO
from engine.application.dtos.inbound.model_call.model_call_tool_dto import ModelCallToolDTO
from session_runtime.application.dtos.outbound.model.model_answer_dto import ModelAnswerDTO
from session_runtime.application.dtos.outbound.model.model_request_dto import ModelRequestDTO


def engine_call_of(request: ModelRequestDTO) -> ModelCallRequestDTO:
    """The same call as the engine's plain data."""
    tools = []
    for tool in request.tools:
        tools.append(
            ModelCallToolDTO(
                name=tool.name,
                description=tool.description,
                parameters=dict(tool.parameters),
                read_only=tool.read_only,
            )
        )
    return ModelCallRequestDTO(
        model_id=request.model_id,
        message=request.message,
        system_prompt=request.system_prompt,
        intent_primary=request.intent_primary,
        intent_secondary=request.intent_secondary,
        intent_confidence=request.intent_confidence,
        response_format_name=request.response_format_name,
        response_format_schema=request.response_format_schema,
        temperature=request.temperature,
        top_p=request.top_p,
        seed=request.seed,
        max_tokens=request.max_tokens,
        reasoning_effort=request.reasoning_effort,
        tools=tuple(tools),
    )


def model_answer_of(engine_answer: ModelCallResponseDTO) -> ModelAnswerDTO:
    """The engine's answer as the runtime's own plain data."""
    raw = None
    if engine_answer.raw is not None:
        raw = dict(engine_answer.raw)
    return ModelAnswerDTO(
        text=engine_answer.text,
        raw=raw,
        prompt_tokens=engine_answer.prompt_tokens,
        completion_tokens=engine_answer.completion_tokens,
        total_tokens=engine_answer.total_tokens,
        model=engine_answer.model,
        provider=engine_answer.provider,
        duration_ms=engine_answer.duration_ms,
        finish_reason=engine_answer.finish_reason,
    )
