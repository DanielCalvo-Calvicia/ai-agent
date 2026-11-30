"""The two ends of the tools link: a call of the runtime as the engine's plain data, and what the engine answers as the shared kernel."""
from typing import Any, Dict, Optional

from engine.application.dtos.inbound.tools.tool_answer_dto import ToolAnswerDTO
from engine.application.dtos.inbound.tools.tool_call_request_dto import ToolCallRequestDTO
from engine.application.dtos.inbound.tools.tool_definition_dto import ToolDefinitionDTO
from engine.application.dtos.inbound.tools.tool_limit_dto import ToolLimitDTO
from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from engine.domain.base_objects.mcp.value_objects.tool_answer import ToolAnswer
from engine.domain.base_objects.mcp.value_objects.tool_scope import ToolScope


def engine_tool_call_of(tool_name: str, arguments: Dict[str, Any], scope: Optional[ToolScope]) -> ToolCallRequestDTO:
    """The call as the engine's plain data, with the limits of its scope (one for each level that sets one)."""
    limits = []
    if scope is not None:
        for limit in scope.limits:
            limits.append(
                ToolLimitDTO(
                    servers=tuple(sorted(limit.servers)),
                    tools=tuple(sorted(limit.tools)),
                )
            )
    return ToolCallRequestDTO(
        tool_name=tool_name,
        arguments=dict(arguments),
        limits=tuple(limits),
    )


def tool_answer_of_dto(answer: ToolAnswerDTO) -> ToolAnswer:
    """The answer of a tool as the shared kernel holds it."""
    return ToolAnswer(
        answer.text,
        answer.is_error,
    )


def tool_definition_of_dto(tool: ToolDefinitionDTO) -> ToolDefinition:
    """A tool a server offers as the shared kernel holds it."""
    return ToolDefinition.of(
        tool.name,
        tool.description,
        tool.parameters,
        read_only=tool.read_only,
    )
