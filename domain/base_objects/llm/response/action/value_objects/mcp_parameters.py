import json
from dataclasses import dataclass
from typing import Any, Dict, Mapping

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class McpParameters:
    """schema: action.mcp_context.parameters. The arguments of a tool call: an object with at least one argument.

    Never logged (the arguments may hold a customer's data).
    """
    value: Mapping[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.value, Mapping) or not self.value:
            raise InvalidValue("Action mcp context parameters cannot be empty.")
        object.__setattr__(self, "value", dict(self.value))

    @staticmethod
    def arguments_of(value: Any) -> Dict[str, Any]:
        """The arguments of a tool call as a dictionary, from what a model wrote: an object (most providers) or a text that holds one
        (Claude, whose strict schema cannot hold a free object). Anything else, or a text that is not a JSON object, is no arguments:
        the step that calls the tool then fills them in. It may be empty; whoever reads it can say it was ignored."""
        if isinstance(value, Mapping):
            return dict(value)
        if isinstance(value, str) and value.strip():
            try:
                parsed = json.loads(value)
            except ValueError:
                return {}
            return parsed if isinstance(parsed, dict) else {}
        return {}
