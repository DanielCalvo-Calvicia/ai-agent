"""The tools door: a call as plain data becomes a scope and a name, and the answers become plain data again."""
from engine.application.dtos.inbound.tools.tool_answer_dto import ToolAnswerDTO
from engine.application.dtos.inbound.tools.tool_call_request_dto import ToolCallRequestDTO
from engine.application.dtos.inbound.tools.tool_definition_dto import ToolDefinitionDTO
from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition, ToolScope


def scope_of(call: ToolCallRequestDTO) -> ToolScope:
    """The scope a call asks for: no limit when it names no server and no tool; otherwise one limit with the servers and the tools it allows (a tool is `server.tool` or a bare
    name)."""
    if not call.allowed_servers and not call.allowed_tools:
        return ToolScope()
    return ToolScope.of(
        {
            "servers": list(call.allowed_servers),
            "tools": list(call.allowed_tools),
        },
    )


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
