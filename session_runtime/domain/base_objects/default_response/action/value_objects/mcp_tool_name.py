from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `McpContext`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/action/value_objects/mcp_context.py
# Used for: the field `action.mcp_context.tool_name` of the answer schema the models write.
class McpToolName(NonBlankText):
    """schema: action.mcp_context.tool_name. The tool to call on the server: not blank."""
    label = "Action mcp context tool name"
