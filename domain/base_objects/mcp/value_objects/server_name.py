from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class ServerName(NonBlankText):
    """The name of an MCP server: the key it has in its file of `mcps/`, and the name a profile and a plan use for it. Not blank."""
    label = "Server name"
