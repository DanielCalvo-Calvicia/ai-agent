from typing import Any, Dict, List, Mapping, Optional

from session_runtime.application.dtos.outbound.configuration.configuration_overview_dto import ConfigurationOverviewDTO
from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from session_runtime.application.selector.tool_scopes import ToolScopes


# Used by: `mcp_view()`.
# Path: session_runtime/application/runtime/dashboard/helpers/mcp_views.py
# Used for: The tools of a server a scope lets through: the declared `allowed_tools` the scope allows; None when the server declares none (every tool it lists,
# limited by the scope).
def _tools_of(servers: Mapping[str, Any], scope: Any, server_name: str) -> Optional[List[str]]:
    """The tools of a server a scope lets through: the declared `allowed_tools` the scope allows; None when the server declares none (every tool it lists, limited by the scope)."""
    allowed = servers[server_name].allowed_tools
    if allowed is None:
        return None
    tools: List[str] = []
    for tool in allowed:
        if scope.allows(server_name, tool):
            tools.append(tool)
    return tools


# Used by: `DashboardService`.
# Path: session_runtime/application/runtime/dashboard/dashboard_service.py
# Used for: The MCP servers that can be used (name, how they are reached, **the host name only**, the tools they allow, how their jobs are followed), the ones
# left out, and for each profile and each step of its flow the servers and tools its ...
def mcp_view(snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO) -> Dict[str, Any]:
    """The MCP servers that can be used (name, how they are reached, **the host name only**, the tools they allow, how their jobs are followed), the ones left out, and for each
    profile and each step of its flow the servers and tools its scope lets it use. **No address, no path, no key.**"""
    servers: Dict[str, Any] = {}
    server_views: List[Dict[str, Any]] = []
    for server in overview.mcp_servers:
        servers[server.name] = server
        allowed = None
        if server.allowed_tools is not None:
            allowed = list(server.allowed_tools)
        server_views.append({
            "name": server.name,
            "transport": server.transport,
            "host": server.host,
            "allowed_tools": allowed,
            "job_protocol": server.job_protocol,
        })
    names = list(servers)
    configuration = snapshot.configuration
    profiles: List[Dict[str, Any]] = []
    for profile_name in sorted(configuration.profiles):
        profile = configuration.profiles[profile_name]
        flow = configuration.flow_of(profile)
        scopes = ToolScopes(profile, flow)
        flow_servers: Dict[str, Any] = {}
        for server_name in scopes.server_names(names):
            flow_servers[server_name] = _tools_of(
                servers,
                scopes.scope_of(),
                server_name,
            )
        steps: List[Dict[str, Any]] = []
        for reference in flow.steps:
            step_name = reference.step.value
            step_scope = scopes.scope_of(step_name)
            step_servers: Dict[str, Any] = {}
            for server_name in scopes.server_names(names, step_name):
                step_servers[server_name] = _tools_of(servers, step_scope, server_name)
            steps.append({
                "step": step_name,
                "servers": step_servers,
            })
        profiles.append({
            "profile": profile_name,
            "servers": flow_servers,
            "steps": steps,
        })
    return {
        "servers": server_views,
        "left_out": list(overview.mcp_errors),
        "profiles": profiles,
    }
