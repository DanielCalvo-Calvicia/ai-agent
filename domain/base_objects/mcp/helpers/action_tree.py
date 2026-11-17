from typing import List, Optional

from domain.base_objects.llm.response.action.action import Action


def subactions_of(action: Action) -> List[Action]:
    """The subactions of an action as a flat list, in the order they were read; empty when it has none."""
    return list(action.subactions.values()) if action.subactions else []


def action_type_of(action: Action) -> Optional[str]:
    """The type of an action as text (`mcp_tool_call`...), or None when it has none."""
    return action.action_type.value if action.action_type else None


def in_execution_order(actions: List[Action]) -> List[Action]:
    """Every action of the tree, each parent after its subactions, in plan order."""
    ordered: List[Action] = []
    for action in actions:
        ordered.extend(in_execution_order(subactions_of(action)))
        ordered.append(action)
    return ordered
