from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `ToolDefinition`.
# Path: engine/domain/base_objects/llm/request/tool/tool.py
# Used for: What a tool does, as shown to the model.
@dataclass(frozen=True)
class ToolDescription:
    """What a tool does, as shown to the model. It may be empty: some servers describe none of their tools."""
    value: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.value, str):
            raise InvalidValue(f"A tool description must be text, not {self.value!r}.")
