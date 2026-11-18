from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Optional

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.llm.response.action.value_objects.action_description import ActionDescription
from domain.base_objects.llm.response.action.value_objects.action_error import ActionError
from domain.base_objects.llm.response.action.value_objects.action_id import ActionId
from domain.base_objects.llm.response.action.value_objects.action_output import ActionOutput
from domain.base_objects.llm.response.action.value_objects.action_type import MCP_ACTION_TYPE, ActionType
from domain.base_objects.llm.response.action.value_objects.dependencies import Dependencies
from domain.base_objects.llm.response.action.value_objects.mcp_context import McpContext
from domain.base_objects.llm.response.action.value_objects.mcp_parameters import McpParameters
from domain.base_objects.llm.response.action.value_objects.required_inputs import RequiredInputs

MAX_SUBACTIONS = 10      # the most subactions one action may have: the `maxItems` of the schema
BLOCKED_BY_CONFIRMATION = "Execution blocked: requires user confirmation before running MCP tools."


@dataclass(eq=False)
class Action:
    """schema: $defs/action. One thing the plan does. An entity: two actions are the same when their `id` is the same.

    It changes while the plan runs (`output`, `error`), so it is not frozen. `subactions` are kept by id, at most MAX_SUBACTIONS.
    """
    id: ActionId
    description: ActionDescription
    action_type: Optional[ActionType] = None
    mcp_context: Optional[McpContext] = None
    dependencies: Optional[Dependencies] = None
    required_inputs: Optional[RequiredInputs] = None
    output: Optional[ActionOutput] = None
    error: Optional[ActionError] = None
    subactions: Optional[Dict[str, Action]] = None

    def __post_init__(self) -> None:
        if self.subactions and len(self.subactions) > MAX_SUBACTIONS:
            raise InvalidValue(f"An action can have at most {MAX_SUBACTIONS} subactions, not {len(self.subactions)}.")

    # -- how it is made ------------------------------------------------------------------------------------------------
    @classmethod
    def of(cls, id: str, description: str, action_type: Optional[str] = None, server_id: Optional[str] = None,
           tool_name: Optional[str] = None, parameters: Optional[Mapping[str, Any]] = None,
           dependencies: Optional[Iterable[str]] = None, required_inputs: Optional[Iterable[str]] = None,
           output: Optional[str] = None, error: Optional[str] = None) -> "Action":
        """An action from plain values. A part that is empty is None: an empty `action_type`, `dependencies`, `required_inputs`,
        `output` or `error` gives no object, and the MCP context is built only when the server, the tool and the arguments are all given."""
        for name, value in (("dependencies", dependencies), ("required_inputs", required_inputs)):
            if isinstance(value, str):          # a text is not a list: it must not be split into letters
                raise InvalidValue(f"{name} must be a list of texts, not {value!r}.")
        dependency_list = list(dependencies or [])
        input_list = list(required_inputs or [])
        return cls(
            id=ActionId(id),
            description=ActionDescription(description),
            action_type=ActionType.of(action_type) if action_type else None,
            mcp_context=McpContext.of(server_id, tool_name, parameters) if server_id and tool_name and parameters else None,
            dependencies=Dependencies(tuple(dependency_list)) if dependency_list else None,
            required_inputs=RequiredInputs(tuple(input_list)) if input_list else None,
            output=ActionOutput(output) if output else None,
            error=ActionError(error) if error else None,
        )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Action":
        """An action from the object the schema describes, with its subactions (the first MAX_SUBACTIONS, each one read the same way).

        The arguments of a tool call may come as an object or as a text that holds one (Claude): see McpParameters.arguments_of.
        A `null` mcp_context is read as none.
        """
        mcp = data.get("mcp_context") or {}
        action = cls.of(
            id=data.get("id", ""),
            description=data.get("description", ""),
            action_type=data.get("action_type", ""),
            server_id=mcp.get("server_id", ""),
            tool_name=mcp.get("tool_name", ""),
            parameters=McpParameters.arguments_of(mcp.get("parameters")),
            dependencies=data.get("dependencies", []),
            required_inputs=data.get("required_inputs", []),
            output=data.get("output", ""),
            error=data.get("error", ""),
        )
        subactions = (data.get("subactions") or [])[:MAX_SUBACTIONS]
        if subactions:
            action.subactions = {sub.id.value: sub for sub in (cls.from_dict(item) for item in subactions)}
        return action

    def to_dict(self) -> Dict[str, Any]:
        """The action as the schema writes it: every key, an empty text or list for what it has not."""
        data: Dict[str, Any] = {
            "id": self.id.value,
            "description": self.description.value,
            "action_type": self.action_type.value if self.action_type else "",
            "dependencies": list(self.dependencies.values) if self.dependencies else [],
            "mcp_context": self.mcp_context.to_dict() if self.mcp_context else {"server_id": "", "tool_name": "", "parameters": {}},
            "required_inputs": list(self.required_inputs.values) if self.required_inputs else [],
            "output": self.output.value if self.output else "",
            "error": self.error.value if self.error else "",
        }
        if self.subactions:
            data["subactions"] = [sub.to_dict() for sub in self.subactions.values()]
        return data

    # -- identity ------------------------------------------------------------------------------------------------------
    def __eq__(self, other: object) -> bool:
        return isinstance(other, Action) and self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)

    # -- what happens to it while the plan runs --------------------------------------------------------------------------
    def mark_success(self, output: str) -> None:
        if self.error is not None:
            raise InvalidValue("Cannot mark success when action has error.")
        self.output = ActionOutput(output)

    def mark_failed(self, error: str) -> None:
        self.error = ActionError(error)

    def clear_error(self) -> None:
        self.error = None

    def add_dependency(self, dependency_id: str) -> None:
        """Makes the action wait for another one. A blank id or one it already waits for is refused."""
        self.dependencies = (self.dependencies or Dependencies()).with_dependency(dependency_id)

    def add_required_input(self, input_name: str) -> None:
        """Adds an input the action needs from the user. (Unlike the old code, an action with no inputs yet gets its first one.)"""
        self.required_inputs = RequiredInputs((input_name,)) if self.required_inputs is None else self.required_inputs.with_input(input_name)

    # -- what can be asked of it -----------------------------------------------------------------------------------------
    def is_successful(self) -> bool:
        return self.output is not None and self.error is None

    def is_failed(self) -> bool:
        return self.error is not None

    def is_pending(self) -> bool:
        return self.output is None and self.error is None

    def has_dependencies(self) -> bool:
        return self.dependencies is not None and len(self.dependencies) > 0

    def requires_input(self) -> bool:
        return self.required_inputs is not None and len(self.required_inputs) > 0

    # -- its place in the tree of the plan ---------------------------------------------------------------------------------

    def subaction_list(self) -> List["Action"]:
        """The subactions of this action as a flat list, in the order they were read; empty when it has none."""
        return list(self.subactions.values()) if self.subactions else []

    def type_name(self) -> Optional[str]:
        """The type of this action as text (`mcp_tool_call`...), or None when it has none."""
        return self.action_type.value if self.action_type else None

    def block_mcp_calls(self) -> None:
        """Marks every MCP tool-call action of this tree (this one and its subactions, subactions first) as failed with the confirmation-blocked
        message. The others are left as they are."""
        for subaction in self.subaction_list():
            subaction.block_mcp_calls()
        if self.type_name() == MCP_ACTION_TYPE:
            self.mark_failed(BLOCKED_BY_CONFIRMATION)

    @staticmethod
    def in_execution_order(actions: List["Action"]) -> List["Action"]:
        """Every action of the trees, each parent after its subactions, in plan order."""
        ordered: List[Action] = []
        for action in actions:
            ordered.extend(Action.in_execution_order(action.subaction_list()))
            ordered.append(action)
        return ordered
