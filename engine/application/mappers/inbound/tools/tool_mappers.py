"""The tools door: a call as plain data becomes a scope and a name, and the answers become plain data again."""
from engine.application.dtos.inbound.tools.tool_answer_dto import ToolAnswerDTO
from engine.application.dtos.inbound.tools.tool_call_request_dto import ToolCallRequestDTO
from engine.application.dtos.inbound.tools.tool_definition_dto import ToolDefinitionDTO
from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition, ToolScope
from engine.domain.base_objects.mcp.value_objects.tool_limit import ToolLimit


def scope_of(call: ToolCallRequestDTO) -> ToolScope:
    """The scope a call asks for: one limit for each level that sets one (a tool is allowed when every limit allows it); no limit at all allows every tool."""
    limits = []
    for limit in call.limits:
        limits.append(
            ToolLimit(
                frozenset(limit.servers),
                frozenset(limit.tools),
            )
        )
    return ToolScope(tuple(limits))


def tool_answer_dto_of(answer: ToolAnswer) -> ToolAnswerDTO:
    return ToolAnswerDTO(
        text=answer.text,
        is_error=answer.is_error,
    )


def tool_definition_dto_of(tool: ToolDefinition) -> ToolDefinitionDTO:
    return ToolDefinitionDTO(
        name=tool.name.value,
        description=tool.description.value,
        parameters=dict(tool.parameters.value),
        read_only=tool.read_only.value,
    )
