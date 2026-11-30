from dataclasses import dataclass


# Used by: `tool_answer_dto_of()`, `ToolsPort`, `ToolsService`, `ToolsAdapter`, `tool_answer_of_dto()`.
# Path: engine/application/mappers/inbound/tools/tool_mappers.py, engine/application/ports/inbound/tools_port.py,
# engine/application/services/tools/tools_service.py, engine/infrastructure/inbound/session_runtime_link/routes/tools_adapter.py,
# session_runtime/application/mappers/outbound/tools/tool_link_mappers.py
# Used for: What a tool call gave back: its text and whether it is an error.
@dataclass(frozen=True)
class ToolAnswerDTO:
    """What a tool call gave back: its text and whether it is an error. It holds a tool answer: it is never logged."""
    text: str
    is_error: bool = False
