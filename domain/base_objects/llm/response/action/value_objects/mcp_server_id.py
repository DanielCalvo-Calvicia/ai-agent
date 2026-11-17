from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class McpServerId(NonBlankText):
    """schema: action.mcp_context.server_id. The name of the MCP server that offers the tool: not blank. Which names are valid is the
    configuration's (mcps/*.json), not the domain's, so it is not an enum."""
    label = "Action mcp context server id"
