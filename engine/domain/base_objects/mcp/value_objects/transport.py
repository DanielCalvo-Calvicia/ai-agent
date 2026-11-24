from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `McpServer`; the tests also use it.
# Path: engine/domain/base_objects/mcp/mcp.py
# Used for: How an MCP server is reached: over the network by `sse` or `streamable_http` (they need a url), or as a program by `stdio` (it needs a command).
class Transport(ValueEnum):
    """How an MCP server is reached: over the network by `sse` or `streamable_http` (they need a url), or as a program by `stdio` (it needs a command).

    Which of them the client can speak is not the domain's to say: the files of `mcps/` hold all three, and the client ignores the one it cannot use.
    """
    SSE = "sse"
    STREAMABLE_HTTP = "streamable_http"
    STDIO = "stdio"

    @property
    def reaches_by_url(self) -> bool:
        return self is not Transport.STDIO
