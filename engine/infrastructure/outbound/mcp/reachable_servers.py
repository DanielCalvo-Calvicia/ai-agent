import re
from typing import Dict, List, Tuple

from engine.application.dtos.outbound.tools import McpServer
from engine.infrastructure.outbound.mcp.jobs.registry import get_protocol

# The transports the MCP client can speak. A server of another type (a program, `stdio`) is not used.
SUPPORTED_TRANSPORTS = ("sse", "streamable_http")

_UNSET_VARIABLE = re.compile(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}")


# Used by: `new_mcp()`; the tests also use it.
# Path: composition_root/dependencies/engine/mcp_dependencies.py
# Used for: Which of the servers of `mcps/` this client can use (T-10.12 hands it all of them, whatever their type or address): a supported transport, a URL
# whose `${NAME}` variables are set, and a job protocol that exists.
class ReachableServers:
    """Which of the servers of `mcps/` this client can use (T-10.12 hands it all of them, whatever their type or address): a supported transport, a URL whose
    `${NAME}` variables are set, and a job protocol that exists. The others are left out with the reason, by server name only (never a URL)."""

    @staticmethod
    def split(servers: List[McpServer]) -> Tuple[List[McpServer], Dict[str, str]]:
        usable: List[McpServer] = []
        problems: Dict[str, str] = {}
        for server in servers:
            problem = ReachableServers.problem_of(server)
            if problem:
                problems[server.name.value] = problem
            else:
                usable.append(server)
        return usable, problems

    @staticmethod
    def problem_of(server: McpServer) -> str:
        """Why the server cannot be used, or an empty text."""
        if server.transport.value not in SUPPORTED_TRANSPORTS:
            return f"the type {server.transport.value!r} is not supported"
        if _UNSET_VARIABLE.search(server.url or ""):
            return "its url is not set (a variable of the file has no value)"
        try:
            get_protocol(server.jobs.protocol)
        except ValueError as error:
            return str(error)
        return ""
