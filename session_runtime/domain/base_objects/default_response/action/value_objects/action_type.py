from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `Action`, `action_type`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/action/action.py,
# session_runtime/domain/base_objects/default_response/action/value_objects/action_type.py
# Used for: the field `action.action_type` of the answer schema the models write.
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
