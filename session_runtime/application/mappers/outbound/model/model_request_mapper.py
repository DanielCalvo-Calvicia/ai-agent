"""The call of a step as plain data, from the request the runtime built."""
from engine.domain.base_objects.llm.request.request import Request
from session_runtime.application.dtos.outbound.model.model_request_dto import ModelRequestDTO
from session_runtime.application.dtos.outbound.model.model_tool_dto import ModelToolDTO


def model_request_of(request: Request) -> ModelRequestDTO:
    """Every part of the request the model must see, as plain data: nothing is dropped and nothing is added."""
    system_prompt = None
    if request.system_prompt is not None:
        system_prompt = request.system_prompt.content.value
    response_format_name = None
    response_format_schema = None
    if request.response_format is not None:
        response_format_name = request.response_format.name.value
        response_format_schema = request.response_format.schema.value
    top_p = None
    if request.top_p is not None:
        top_p = request.top_p.value
    reasoning_effort = None
    if request.reasoning is not None:
        reasoning_effort = request.reasoning.effort.value
    intent = request.intent.to_dict()
    tools = []
    for tool in request.tools:
        tools.append(
            ModelToolDTO(
                name=tool.name.value,
                description=tool.description.value,
                parameters=dict(tool.parameters.value),
                read_only=tool.read_only.value,
            )
        )
    return ModelRequestDTO(
        model_id=request.model.id,
        message=request.message.content.value,
        system_prompt=system_prompt,
        intent_primary=intent["primary"],
        intent_secondary=tuple(intent["secondary"]),
        intent_confidence=intent["confidence"],
        response_format_name=response_format_name,
        response_format_schema=response_format_schema,
        temperature=request.temperature.value,
        top_p=top_p,
        seed=request.seed,
        max_tokens=request.max_tokens.value,
        reasoning_effort=reasoning_effort,
        tools=tuple(tools),
    )
