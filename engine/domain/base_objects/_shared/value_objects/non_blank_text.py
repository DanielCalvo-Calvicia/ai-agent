from dataclasses import dataclass
from typing import ClassVar

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `FlowName`, `ActionDescription`, `ActionError`, `ActionId`, `ActionOutput`, `McpServerId`, `McpToolName`, `Language`, `MissingField`, `WhyNeeded` and
# 15 more.
# Path: engine/domain/base_objects/flow/value_objects/flow_name.py, session_runtime/domain/base_objects/default_response/action/value_objects/action_description.py,
# session_runtime/domain/base_objects/default_response/action/value_objects/action_error.py, session_runtime/domain/base_objects/default_response/action/value_objects/action_id.py,
# session_runtime/domain/base_objects/default_response/action/value_objects/action_output.py, session_runtime/domain/base_objects/default_response/action/value_objects/mcp_server_id.py,
# session_runtime/domain/base_objects/default_response/action/value_objects/mcp_tool_name.py, session_runtime/domain/base_objects/default_response/constraints/value_objects/language.py and 17 more
# files
# Used for: The base of the value objects that are one text that is never blank (`Summary`, `ActionId`, `ToolName`...).
@dataclass(frozen=True)
class NonBlankText:
    """The base of the value objects that are one text that is never blank (`Summary`, `ActionId`, `ToolName`...).

    A subclass is a one-line class that names itself in `label`, so the message of a refusal says which value was wrong.
    """
    value: str
    label: ClassVar[str] = "The text"

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise InvalidValue(f"{self.label} cannot be empty.")
