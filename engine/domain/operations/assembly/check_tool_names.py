from typing import List, Mapping, Optional, Sequence

from engine.domain.base_objects.mcp.value_objects.tool_limit import ToolLimit

# server name -> the tools it allows (None or empty: it lists none, so a `server.tool` of it cannot be checked)
McpServers = Mapping[str, Optional[Sequence[str]]]


def check_tool_names(where: str, limit: Optional[ToolLimit], mcp_servers: Optional[McpServers]) -> List[str]:
    """The problems of the names in ONE `tools` limit (of a profile, a flow, a step or an override): an unknown server, an unknown tool, a bare tool name that
    two servers own, a `server.tool` of a server that lists no allowed tools.

    `where` says which level it is (`tools`, `overrides.draft_writer.tools`...) and starts every message. With no `mcp_servers` (no snapshot of the tools)
    the names are not checked.
    """
    if limit is None or mcp_servers is None:
        return []
    problems: List[str] = []
    for server in sorted(limit.servers):
        if server not in mcp_servers:
            problems.append(f"{where}.servers: unknown MCP server {server!r}. Servers: {', '.join(mcp_servers) or 'none'}")
    for reference in sorted(limit.tools):
        server, dot, tool = reference.partition(".")
        if dot:
            if server not in mcp_servers:
                problems.append(f"{where}.tools: unknown MCP server {server!r} in {reference!r}")
            elif not mcp_servers[server]:
                problems.append(f"{where}.tools: {server!r} lists no allowed tools, so {reference!r} cannot be checked")
            elif tool not in mcp_servers[server]:
                problems.append(f"{where}.tools: {server!r} has no tool {tool!r}. Tools: {', '.join(mcp_servers[server])}")
            continue
        owners = [name for name, listed in mcp_servers.items() if listed and reference in listed]
        if not owners:
            problems.append(f"{where}.tools: no MCP server has a tool {reference!r}")
        elif len(owners) > 1:
            problems.append(f"{where}.tools: {reference!r} is a tool of {' and '.join(owners)}: write it as server.tool")
    return problems
