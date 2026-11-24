from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.default_response.action.value_objects.action_description import ActionDescription
from session_runtime.domain.base_objects.default_response.action.value_objects.action_error import ActionError
from session_runtime.domain.base_objects.default_response.action.value_objects.action_id import ActionId
from session_runtime.domain.base_objects.default_response.action.value_objects.action_output import ActionOutput
from session_runtime.domain.base_objects.default_response.action.value_objects.action_type import MCP_ACTION_TYPE, ActionType
from session_runtime.domain.base_objects.default_response.action.value_objects.dependencies import Dependencies
from session_runtime.domain.base_objects.default_response.action.value_objects.mcp_context import McpContext
from session_runtime.domain.base_objects.default_response.action.value_objects.mcp_parameters import McpParameters
from session_runtime.domain.base_objects.default_response.action.value_objects.required_inputs import RequiredInputs

MAX_SUBACTIONS = 10      # the most subactions one action may have: the `maxItems` of the schema
BLOCKED_BY_CONFIRMATION = "Execution blocked: requires user confirmation before running MCP tools."


# Used by: `ActionAsker`, `ActionExecutor`, `inputs_needed_by()`, `is_action_ready()`, `settle_ready_actions()`, `McpAction`, `OperatorAttempts`, `ToolCaller`,
# `ToolResultCleaner`, `ActionResults` and 3 more; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/action_asker.py, session_runtime/application/runtime/steps/code/action_executor.py, session_runtime/application/runtime/steps/code/mcp_action.py,
# session_runtime/application/runtime/steps/code/operator_attempts.py, session_runtime/application/runtime/steps/code/tool_caller.py, session_runtime/application/runtime/steps/code/tool_result_cleaner.py,
# session_runtime/domain/base_objects/session_objects/flow_run/entities/action_results.py, session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py and 2 more files
# Used for: the `action` definition of the answer schema the models write.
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
        for name, list_argument in (
            ("dependencies", dependencies),
            ("required_inputs", required_inputs),
        ):
            if isinstance(
                list_argument,
                str,
            ):          # a text is not a list: it must not be split into letters
                raise InvalidValue(f"{name} must be a list of texts, not {list_argument!r}.")
        dependency_list = list(dependencies or [])
        input_list = list(required_inputs or [])

        action_type_object = None
        if action_type:
            action_type_object = ActionType.of(action_type)

        mcp_context_object = None
        if server_id and tool_name and parameters:
            mcp_context_object = McpContext.of(server_id, tool_name, parameters)

        dependencies_object = None
        if dependency_list:
            dependencies_object = Dependencies(tuple(dependency_list))

        required_inputs_object = None
        if input_list:
            required_inputs_object = RequiredInputs(tuple(input_list))

        output_object = None
        if output:
            output_object = ActionOutput(output)

        error_object = None
        if error:
            error_object = ActionError(error)

        return cls(
            id=ActionId(id),
            description=ActionDescription(description),
            action_type=action_type_object,
            mcp_context=mcp_context_object,
            dependencies=dependencies_object,
            required_inputs=required_inputs_object,
            output=output_object,
            error=error_object,
        )

    @classmethod
    def from_dict(cls, action_dict: Mapping[str, Any]) -> "Action":
        """An action from the object the schema describes, with its subactions (the first MAX_SUBACTIONS, each one read the same way).

        The arguments of a tool call may come as an object or as a text that holds one (Claude): see McpParameters.arguments_of.
        A `null` mcp_context is read as none.
        """
        mcp = action_dict.get("mcp_context") or {}
        action = cls.of(
            id=action_dict.get("id", ""),
            description=action_dict.get("description", ""),
            action_type=action_dict.get("action_type", ""),
            server_id=mcp.get("server_id", ""),
            tool_name=mcp.get("tool_name", ""),
            parameters=McpParameters.arguments_of(mcp.get("parameters")),
            dependencies=action_dict.get("dependencies", []),
            required_inputs=action_dict.get("required_inputs", []),
            output=action_dict.get("output", ""),
            error=action_dict.get("error", ""),
        )
        subaction_dicts = (action_dict.get("subactions") or [])[:MAX_SUBACTIONS]
        if subaction_dicts:
            subactions_by_id: Dict[str, Action] = {}
            for subaction_dict in subaction_dicts:
                subaction = cls.from_dict(subaction_dict)
                subactions_by_id[subaction.id.value] = subaction
            action.subactions = subactions_by_id
        return action

    def to_dict(self) -> Dict[str, Any]:
        """The action as the schema writes it: every key, an empty text or list for what it has not."""
        action_type_text = ""
        if self.action_type:
            action_type_text = self.action_type.value

        dependency_list: List[str] = []
        if self.dependencies:
            dependency_list = list(self.dependencies.values)

        mcp_context_dict: Dict[str, Any] = {"server_id": "", "tool_name": "", "parameters": {}}
        if self.mcp_context:
            mcp_context_dict = self.mcp_context.to_dict()

        required_input_list: List[str] = []
        if self.required_inputs:
            required_input_list = list(self.required_inputs.values)

        output_text = ""
        if self.output:
            output_text = self.output.value

        error_text = ""
        if self.error:
            error_text = self.error.value

        action_dict: Dict[str, Any] = {
            "id": self.id.value,
            "description": self.description.value,
            "action_type": action_type_text,
            "dependencies": dependency_list,
            "mcp_context": mcp_context_dict,
            "required_inputs": required_input_list,
            "output": output_text,
            "error": error_text,
        }
        if self.subactions:
            action_dict["subactions"] = [subaction.to_dict() for subaction in self.subactions.values()]
        return action_dict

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
        if self.required_inputs is None:
            self.required_inputs = RequiredInputs((input_name,))
        else:
            self.required_inputs = self.required_inputs.with_input(input_name)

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
