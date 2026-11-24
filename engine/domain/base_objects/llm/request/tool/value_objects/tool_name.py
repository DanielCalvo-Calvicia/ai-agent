from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `ToolDefinition`, `DirectCall`; the tests also use it.
# Path: engine/domain/base_objects/llm/request/tool/tool.py, session_runtime/domain/base_objects/session_objects/tool_call/value_objects/direct_call.py
# Used for: The name of a tool, as its server knows it: not blank.
@dataclass(frozen=True)
class ToolName:
    """The name of a tool, as its server knows it: not blank."""
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise InvalidValue("A tool name cannot be empty.")
