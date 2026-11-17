from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class ActionType(ValueEnum):
    """schema: action.action_type. The category that tells the executor how to run an action: the seven values of the schema, no others."""
    ANALYSIS = "analysis"
    GENERATION = "generation"
    TRANSFORMATION = "transformation"
    DECISION = "decision"
    RETRIEVAL = "retrieval"
    CLARIFICATION = "clarification"
    MCP_TOOL_CALL = "mcp_tool_call"


MCP_ACTION_TYPE = ActionType.MCP_TOOL_CALL.value      # "mcp_tool_call": the only type that calls a tool (the one copy of this text)
