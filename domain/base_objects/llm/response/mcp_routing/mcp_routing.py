from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Mapping, Union

from domain.base_objects.llm.response.mcp_routing.value_objects.required_servers import RequiredServers


@dataclass(frozen=True)
class MCPRouting:
    """schema: mcp_routing. Which MCP servers a request needs; empty when it needs none."""
    required_servers: RequiredServers = field(default_factory=RequiredServers)

    @classmethod
    def of(cls, required_servers: Union[str, Iterable[str]] = ()) -> "MCPRouting":
        """From a list of names, or from one name (it is a list of one)."""
        names = [required_servers] if isinstance(required_servers, str) else list(required_servers)
        return cls(RequiredServers(tuple(names)))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MCPRouting":
        return cls.of(data["required_servers"])

    def requires_routing(self) -> bool:
        return len(self.required_servers) > 0

    def to_dict(self) -> Dict[str, List[str]]:
        return {"required_servers": list(self.required_servers.values)}
