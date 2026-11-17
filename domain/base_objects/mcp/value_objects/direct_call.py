from dataclasses import dataclass
from typing import Any, Dict, Mapping

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.llm.request.tool.value_objects.tool_name import ToolName


@dataclass(frozen=True)
class DirectCall:
    """The call an action describes: the tool and its arguments, as the plan wrote them. A call whose tool and arguments are decided is made by
    code, not by a model that rewrites the answer (ADR-019). It names no server and no tool of any server in particular.

    The arguments may hold a customer's data: never logged.
    """
    tool: ToolName
    arguments: Mapping[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.arguments, Mapping):
            raise InvalidValue(f"The arguments of a call must be an object, not {self.arguments!r}.")
        object.__setattr__(self, "arguments", dict(self.arguments))

    @classmethod
    def of(cls, tool: str, arguments: Mapping[str, Any]) -> "DirectCall":
        return cls(ToolName(tool), arguments)
