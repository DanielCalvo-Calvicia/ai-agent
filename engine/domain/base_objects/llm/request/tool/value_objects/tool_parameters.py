from dataclasses import dataclass
from typing import Any, Dict, Mapping

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `ToolDefinition`; the tests also use it.
# Path: engine/domain/base_objects/llm/request/tool/tool.py
# Used for: The JSON schema of the arguments of a tool: an object (the server's own, kept as it came).
@dataclass(frozen=True)
class ToolParameters:
    """The JSON schema of the arguments of a tool: an object (the server's own, kept as it came)."""
    value: Mapping[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.value, Mapping):
            raise InvalidValue(f"The parameters of a tool must be a JSON schema object, not {self.value!r}.")
        object.__setattr__(
            self,
            "value",
            dict(self.value),
        )
