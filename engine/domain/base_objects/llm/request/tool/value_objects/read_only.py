from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `ToolDefinition`, `_not_read_only()`; the tests also use it.
# Path: engine/domain/base_objects/llm/request/tool/tool.py
# Used for: True when the server says the tool changes nothing (the MCP `readOnlyHint`).
@dataclass(frozen=True)
class ReadOnly:
    """True when the server says the tool changes nothing (the MCP `readOnlyHint`). A tool that says nothing is not read-only."""
    value: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.value, bool):
            raise InvalidValue(f"read_only must be true or false, not {self.value!r}.")
