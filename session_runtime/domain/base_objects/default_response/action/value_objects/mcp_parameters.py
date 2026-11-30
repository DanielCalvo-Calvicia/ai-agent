import json
from dataclasses import dataclass
from typing import Any, Dict, Mapping

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `Action`, `McpContext`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/action/action.py,
# session_runtime/domain/base_objects/default_response/action/value_objects/mcp_context.py
# Used for: the field `action.mcp_context.parameters` of the answer schema the models write.
@dataclass(frozen=True)
class McpParameters:
    """schema: action.mcp_context.parameters. The arguments of a tool call: an object with at least one argument.

    Never logged (the arguments may hold a customer's data).
    """
    value: Mapping[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.value, Mapping) or not self.value:
            raise InvalidValue("Action mcp context parameters cannot be empty.")
        object.__setattr__(
            self,
            "value",
            dict(self.value),
        )

    @staticmethod
    def arguments_of(raw_arguments: Any) -> Dict[str, Any]:
        """The arguments of a tool call as a dictionary, from what a model wrote: an object (most providers) or a text that holds one
        (Claude, whose strict schema cannot hold a free object). Anything else, or a text that is not a JSON object, is no arguments:
        the step that calls the tool then fills them in. It may be empty; whoever reads it can say it was ignored."""
        if isinstance(raw_arguments, Mapping):
            return dict(raw_arguments)
        if isinstance(raw_arguments, str) and raw_arguments.strip():
            try:
                parsed = json.loads(raw_arguments)
            except ValueError:
                return {}
            return parsed if isinstance(parsed, dict) else {}
        return {}
