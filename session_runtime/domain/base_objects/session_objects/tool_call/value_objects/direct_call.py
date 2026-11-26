from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm.request.tool.value_objects.tool_name import ToolName
from session_runtime.domain.base_objects.default_response.action.action import Action
from session_runtime.domain.base_objects.default_response.action.value_objects.action_type import MCP_ACTION_TYPE


# Used by: `McpAction`, `ToolCaller`, `DirectToolCall`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/mcp_action.py, session_runtime/application/runtime/steps/code/tool_caller.py,
# session_runtime/application/runtime/tools/direct_tool_call.py
# Used for: The call an action describes: the tool and its arguments, as the plan wrote them.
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
        object.__setattr__(
            self,
            "arguments",
            dict(self.arguments),
        )

    @classmethod
    def of(cls, tool: str, arguments: Mapping[str, Any]) -> "DirectCall":
        return cls(
            ToolName(tool),
            arguments,
        )

    @classmethod
    def of_action(cls, action: Action) -> Optional["DirectCall"]:
        """The call code can make for this action, or None when a model has to run it: an action that is not a tool call, that needs the result of
        another action (dependencies, subactions), or whose `mcp_context` is not complete (it lacks the tool or the arguments)."""
        if action.type_name() != MCP_ACTION_TYPE:
            return None
        if action.has_dependencies() or action.subaction_list():
            return None
        context = action.mcp_context
        if context is None or not context.parameters.value:
            return None
        return cls.of(context.tool_name.value, context.parameters.value)
