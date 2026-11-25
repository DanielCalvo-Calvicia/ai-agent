from typing import Any, Callable, Dict, Tuple

from session_runtime.application.runtime.tools.tool_servers import ToolServers
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.mcp.helpers.action_outputs import with_outputs
from session_runtime.domain.operations.flow.emotion_result import emotion_result
from session_runtime.domain.operations.flow.load_from_response import load_from_response
from session_runtime.domain.operations.flow.motion_plan_result import motion_plan_result

# What a step is told (`input`) and what a step run once per action is told besides its action (`extra`). They were one file each in `inputs/` and `extras/` until
# T-11.3; a step declaration names them and `NamedFunctions` below is the table of names. The `apply` functions are in `domain/operations/flow`.


# Used by: `named_functions`; the tests also use it.
# Path: session_runtime/application/runtime/steps/helpers/named_functions.py
# Used for: The user message with the earlier turns before it and the answers the user gave after it (the triage and the motion planner).
def message_with_history(state: FlowState, servers: ToolServers) -> str:
    """The user message with the earlier turns before it and the answers the user gave after it (the triage and the motion planner)."""
    return state.message_with_history()


# Used by: `named_functions`; the tests also use it.
# Path: session_runtime/application/runtime/steps/helpers/named_functions.py
# Used for: What the project manager is told: the goal, the category, the servers it may use and, when there are some, the earlier turns and the answers of the
# user.
def planner_input(state: FlowState, servers: ToolServers) -> Dict[str, Any]:
    """What the project manager is told: the goal, the category, the servers it may use and, when there are some, the earlier turns and the answers of the user."""
    told: Dict[str, Any] = {
        "user_goal": state.user_goal,
        "task_category": state.task_category,
        "available_mcp_servers": servers.describe(),
    }
    if state.history:
        told["conversation_history"] = state.history_as_dicts()
    if state.answers:
        told["user_answers"] = state.answers_as_dicts()
    return told


# Used by: `named_functions`; the tests also use it.
# Path: session_runtime/application/runtime/steps/helpers/named_functions.py
# Used for: What the safety gate is told: the plan and the next step, and the answers of the user when there are some.
def safety_input(state: FlowState, servers: ToolServers) -> Dict[str, Any]:
    """What the safety gate is told: the plan and the next step, and the answers of the user when there are some."""
    told: Dict[str, Any] = {"actions": state.actions, "next_step": state.next_step}
    if state.answers:
        told["user_answers"] = state.answers_as_dicts()
    return told


# Used by: `named_functions`; the tests also use it.
# Path: session_runtime/application/runtime/steps/helpers/named_functions.py
# Used for: What the emotion reader is told: what the user said and what the robot answers.
def exchange_text(state: FlowState, servers: ToolServers) -> str:
    """What the emotion reader is told: what the user said and what the robot answers."""
    state = ExpressionFlowState.cast(state)
    return f"What the user said:\n{state.message}\n\nWhat the robot answers:\n{state.reply}"


# Used by: `named_functions`; the tests also use it.
# Path: session_runtime/application/runtime/steps/helpers/named_functions.py
# Used for: What the tool selector of the fast flow is told: the user's words, the goal, and only the READ-ONLY tools of its scope (ADR-019, T-08.4).
def selector_input(state: FlowState, servers: ToolServers) -> Dict[str, Any]:
    """What the tool selector of the fast flow is told: the user's words, the goal, and only the READ-ONLY tools of its scope (ADR-019, T-08.4)."""
    told: Dict[str, Any] = {
        "user_message": state.message,
        "user_goal": state.user_goal,
        "task_category": state.task_category,
        "available_mcp_servers": servers.describe(read_only_only=True),
    }
    if state.history:
        told["conversation_history"] = state.history_as_dicts()
    if state.answers:
        told["user_answers"] = state.answers_as_dicts()
    return told


# Used by: `named_functions`; the tests also use it.
# Path: session_runtime/application/runtime/steps/helpers/named_functions.py
# Used for: What the worker is told besides its action: the goal and the results of the actions it needs.
def worker_extra(state: FlowState, servers: ToolServers, dependency_outputs: Dict[str, str], subaction_outputs: Dict[str, str]) -> Dict[str, Any]:
    """What the worker is told besides its action: the goal and the results of the actions it needs."""
    return with_outputs({"user_goal": state.user_goal}, dependency_outputs, subaction_outputs)


# Used by: `named_functions`; the tests also use it.
# Path: session_runtime/application/runtime/steps/helpers/named_functions.py
# Used for: What the operator is told besides its action: the servers, the safety verdict and the results of the actions it needs.
def operator_extra(state: FlowState, servers: ToolServers, dependency_outputs: Dict[str, str], subaction_outputs: Dict[str, str]) -> Dict[str, Any]:
    """What the operator is told besides its action: the servers, the safety verdict and the results of the actions it needs."""
    return with_outputs(
        {
            "available_mcp_servers": servers.describe(),
            "safety_and_validation": state.safety_and_validation,
        },
        dependency_outputs,
        subaction_outputs,
    )


# The functions a step declaration (`step_defs/<name>.json`) may name when a plain list of fields is not enough: `input` builds what the model is told, `apply` writes its
# answer into the state, `extra` is what a step run once per action is told besides the action. A developer writes one and adds it to its table; a declaration cannot
# invent one, and the assembly refuses a name that is not in these tables (`named_function_names`). It was `INPUTS`, `APPLIES`, `EXTRAS` and `TABLES` of
# `runtime/step/functions.py`, then the class `NamedFunctions`: the tables never change, so nothing needs to be stored.
#
# Signatures: an input is `(state, servers) -> text or data`; an apply is `(state, response) -> None`; an extra is `(state, servers, dependency_outputs, subaction_outputs) -> data`.
INPUT_FUNCTIONS: Dict[str, Callable] = {
    "message_with_history": message_with_history,
    "planner_input": planner_input,
    "safety_input": safety_input,
    "exchange_text": exchange_text,
    "selector_input": selector_input,
}
APPLY_FUNCTIONS: Dict[str, Callable] = {
    "load_from_response": load_from_response,
    "motion_plan_result": motion_plan_result,
    "emotion_result": emotion_result,
}
EXTRA_FUNCTIONS: Dict[str, Callable] = {
    "worker_extra": worker_extra,
    "operator_extra": operator_extra,
}
FUNCTION_TABLES: Dict[str, Dict[str, Callable]] = {
    "input": INPUT_FUNCTIONS,
    "apply": APPLY_FUNCTIONS,
    "extra": EXTRA_FUNCTIONS,
}


# Used by: `ActionExecutor`, `StepBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/action_executor.py, session_runtime/application/selector/step_builder.py
# Used for: The function of a slot by its name.
def named_function(slot: str, name: str) -> Callable:
    """The function of a slot by its name. A ConfigError that lists the valid names when there is none."""
    table = FUNCTION_TABLES.get(slot)
    if table is None:
        raise ConfigError(f"functions: unknown key {slot!r}. Keys: {', '.join(FUNCTION_TABLES)}")
    if name not in table:
        raise ConfigError(f"functions.{slot}: {name!r} is not a function of application/steps. Functions: {', '.join(table) or 'none'}")
    return table[name]


# Used by: no other production code; only the tests use it.
# Path: session_runtime/application/runtime/steps/helpers/named_functions.py (defined here, not used by another file)
# Used for: The names a declaration may use in a slot.
def named_function_names(slot: str) -> Tuple[str, ...]:
    """The names a declaration may use in a slot."""
    return tuple(FUNCTION_TABLES[slot])
