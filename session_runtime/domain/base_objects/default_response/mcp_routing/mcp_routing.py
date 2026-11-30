from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Mapping, Union

from session_runtime.domain.base_objects.default_response.mcp_routing.value_objects.required_servers import RequiredServers


# Used by: `Response`, `_mcp_routing_of()`, `FlowState`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/response.py, session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py
# Used for: the field `mcp_routing` of the answer schema the models write.
@dataclass(frozen=True)
class MCPRouting:
    """schema: mcp_routing. Which MCP servers a request needs; empty when it needs none."""
    required_servers: RequiredServers = field(default_factory=RequiredServers)

    @classmethod
    def of(cls, required_servers: Union[str, Iterable[str]] = ()) -> "MCPRouting":
        """From a list of names, or from one name (it is a list of one)."""
        if isinstance(required_servers, str):
            names = [required_servers]
        else:
            names = list(required_servers)
        return cls(RequiredServers(tuple(names)))

    @classmethod
    def from_dict(cls, routing_dict: Mapping[str, Any]) -> "MCPRouting":
        return cls.of(routing_dict["required_servers"])

    def requires_routing(self) -> bool:
        return len(self.required_servers) > 0

    def to_dict(self) -> Dict[str, List[str]]:
        return {"required_servers": list(self.required_servers.values)}
