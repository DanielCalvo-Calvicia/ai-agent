from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `ScopedTools`, `McpToolsPort`, `MCPToolExecutor`, `_refusal()`, `_give_up()`, `follow_up()`, `follow_up`; the tests also use it.
# Path: engine/application/services/tools/scoped_tools.py, engine/application/ports/outbound/mcp_tools_port.py, engine/infrastructure/outbound/mcp/execution/tool_executor.py,
# engine/infrastructure/outbound/mcp/jobs/follow_up.py
# Used for: What a tool call gave back: its text and whether it is an error.
@dataclass(frozen=True)
class ToolAnswer:
    """What a tool call gave back: its text and whether it is an error. An error answer may be empty, so the text is not checked for blanks.

    It replaces the dictionary `{"result": text, "is_error": False}` or `{"error": text, "is_error": True}` of the old port. It holds a tool answer: no log
    line, metric or span holds it.
    """
    text: str
    is_error: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.text, str):
            raise InvalidValue(f"A tool answer is a text, not {self.text!r}.")
        if not isinstance(self.is_error, bool):
            raise InvalidValue(f"is_error must be a real true or false, not {self.is_error!r}.")

    @classmethod
    def success(cls, text: str) -> "ToolAnswer":
        return cls(text, False)

    @classmethod
    def failure(cls, text: str) -> "ToolAnswer":
        return cls(text, True)
