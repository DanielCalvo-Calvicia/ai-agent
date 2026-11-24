from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `McpServer`; the tests also use it.
# Path: engine/domain/base_objects/mcp/mcp.py
# Used for: The name of an MCP server: the key it has in its file of `mcps/`, and the name a profile and a plan use for it.
class ServerName(NonBlankText):
    """The name of an MCP server: the key it has in its file of `mcps/`, and the name a profile and a plan use for it. Not blank."""
    label = "Server name"
