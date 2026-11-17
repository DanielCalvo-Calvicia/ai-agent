from typing import List

from domain.base_objects.llm.response.action.action import Action
from domain.base_objects.llm.response.action.value_objects.action_type import MCP_ACTION_TYPE
from domain.base_objects.mcp.helpers.action_tree import action_type_of, subactions_of

BLOCKED_BY_CONFIRMATION = "Execution blocked: requires user confirmation before running MCP tools."


def mark_mcp_actions_blocked(actions: List[Action]) -> None:
    """Marks every MCP tool-call action in the tree as failed with the confirmation-blocked message, subactions first. The others are left as they are."""
    for action in actions:
        mark_mcp_actions_blocked(subactions_of(action))
        if action_type_of(action) == MCP_ACTION_TYPE:
            action.mark_failed(BLOCKED_BY_CONFIRMATION)
