from typing import Optional

from domain.base_objects.llm.response.action.action import Action
from domain.base_objects.llm.response.action.value_objects.action_type import MCP_ACTION_TYPE
from domain.base_objects.mcp.helpers.action_tree import action_type_of, subactions_of
from domain.base_objects.mcp.value_objects.direct_call import DirectCall


def direct_call_of(action: Action) -> Optional[DirectCall]:
    """The call code can make for this action, or None when a model has to run it: an action that is not a tool call, that needs the result of
    another action (dependencies, subactions), or whose `mcp_context` is not complete (it lacks the tool or the arguments)."""
    if action_type_of(action) != MCP_ACTION_TYPE:
        return None
    if action.has_dependencies() or subactions_of(action):
        return None
    context = action.mcp_context
    if context is None or not context.parameters.value:
        return None
    return DirectCall.of(context.tool_name.value, context.parameters.value)
