from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.mcp.value_objects.job_settings import JobSettings
from engine.domain.base_objects.mcp.value_objects.server_name import ServerName
from engine.domain.base_objects.mcp.value_objects.transport import Transport

# The keys a server of `mcps/*.json` may have. Another key is a typo and is refused, so it does not silently do nothing.
KNOWN_KEYS = (
    "type",
    "url",
    "command",
    "args",
    "allowed_tools",
    "job_protocol",
    "job_read_tool",
    "job_cancel_tool",
    "job_recall_tools",
)


# Used by: `CapabilitiesContainer`, `McpAdapters`, `new_mcp()`, `_allowed_tools_by_server()`, `PackAssembler`, `ConfigLoader`, `AssemblyResult`,
# `PackedAssembly`, `MCPToolCatalog`, `MCPClientManager` and 3 more; the tests also use it.
# Path: composition_root/containers/engine/capabilities_container.py, composition_root/containers/engine/mcp_adapters.py,
# composition_root/dependencies/engine/mcp_dependencies.py, engine/application/assembly/agent_assembler.py, engine/application/assembly/pack_assembler.py,
# engine/application/services/files/config_loader.py, engine/domain/base_objects/agent_configuration/value_objects/assembly_result.py,
# engine/domain/base_objects/agent_configuration/value_objects/packed_assembly.py and 4 more files
# Used for: An MCP server of `mcps/*.json`: how to reach it, which of its tools may be used, and how its jobs are followed (ADR-011, ADR-018).
@dataclass(frozen=True)
class McpServer:
    """An MCP server of `mcps/*.json`: how to reach it, which of its tools may be used, and how its jobs are followed (ADR-011, ADR-018).

    The data of the file only. `${NAME}` in a url or an argument is kept as written: reading the variable is the application's job, as is
    knowing which transports the client can speak. A server that reaches over the network needs a `url`, one that is a program needs a `command`.
    """
    name: ServerName
    transport: Transport
    url: Optional[str] = None
    command: Optional[str] = None
    args: Tuple[str, ...] = ()
    allowed_tools: Optional[Tuple[str, ...]] = None      # None: every tool the server lists
    jobs: JobSettings = field(default_factory=JobSettings)

    def __post_init__(self) -> None:
        if self.transport.reaches_by_url:
            if not isinstance(self.url, str) or not self.url.strip():
                raise InvalidValue(f"The server {self.name.value!r} is of type {self.transport.value!r} and needs a url.")
        elif not isinstance(self.command, str) or not self.command.strip():
            raise InvalidValue(f"The server {self.name.value!r} is of type {self.transport.value!r} and needs a command.")
        if not isinstance(
            self.args,
            (list, tuple),
        ) or any(not isinstance(
            arg,
            str,
        ) for arg in self.args):
            raise InvalidValue(f"The args of the server {self.name.value!r} must be a list of texts.")
        object.__setattr__(
            self,
            "args",
            tuple(self.args),
        )
        if self.allowed_tools is not None:
            if isinstance(self.allowed_tools, (list, tuple)):
                tools = tuple(self.allowed_tools)
            else:
                tools = ()
            if not tools or any(not isinstance(tool, str) or not tool.strip() for tool in tools):
                raise InvalidValue(f"allowed_tools of the server {self.name.value!r} must be a list of tool names (or leave it out).")
            object.__setattr__(self, "allowed_tools", tools)
        if self.jobs.follows_jobs and self.allowed_tools:
            for field_name, tool in self.jobs.named_tools():
                if tool not in self.allowed_tools:
                    raise InvalidValue(f"{field_name} {tool!r} is not in allowed_tools")

    def allows_tool(self, tool: str) -> bool:
        """Whether a tool may be used: every tool when the server lists no `allowed_tools`, else the listed ones."""
        return self.allowed_tools is None or tool in self.allowed_tools

    @classmethod
    def from_dict(cls, name: str, config: Mapping[str, Any]) -> "McpServer":
        """A server from the config a file gives under its name. The type is `stdio` when the file says none."""
        unknown = [key for key in config if key not in KNOWN_KEYS]
        if unknown:
            raise InvalidValue(f"The server {name!r} has the key {unknown[0]!r}, which is not one of: {', '.join(KNOWN_KEYS)}.")
        allowed = config.get("allowed_tools")
        return cls(
            name=ServerName(name),
            transport=Transport.of(config.get("type", Transport.STDIO.value)),
            url=config.get("url"),
            command=config.get("command"),
            args=config.get("args") or (),
            allowed_tools=allowed if allowed else None,
            jobs=JobSettings.from_config(config),
        )

    @classmethod
    def many_from_dict(cls, file_content: Mapping[str, Mapping[str, Any]]) -> List["McpServer"]:
        """Every server of a file: the file is `{ "<server name>": { ...config } }`."""
        servers: List["McpServer"] = []
        for name, config in file_content.items():
            servers.append(cls.from_dict(name, config))
        return servers

    def to_dict(self) -> Dict[str, Any]:
        """The config as a file writes it (the name is the key of the file, not part of it): only what the server has."""
        config: Dict[str, Any] = {"type": self.transport.value}
        if self.url is not None:
            config["url"] = self.url
        if self.command is not None:
            config["command"] = self.command
        if self.args:
            config["args"] = list(self.args)
        if self.allowed_tools is not None:
            config["allowed_tools"] = list(self.allowed_tools)
        config.update(self.jobs.to_config())
        return config
