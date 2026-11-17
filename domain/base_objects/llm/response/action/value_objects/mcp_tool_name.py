from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class McpToolName(NonBlankText):
    """schema: action.mcp_context.tool_name. The tool to call on the server: not blank."""
    label = "Action mcp context tool name"
