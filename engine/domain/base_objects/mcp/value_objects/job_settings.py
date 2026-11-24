from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue

NO_JOBS = "none"      # the default: the server has no jobs, so nothing is followed


# Used by: `McpServer`; the tests also use it.
# Path: engine/domain/base_objects/mcp/mcp.py
# Used for: How a server's job answers are followed (ADR-018): the protocol that finds the jobs in an answer, the tool that reads a job and the one that cancels
# it, and the tools that are called again instead of read.
@dataclass(frozen=True)
class JobSettings:
    """How a server's job answers are followed (ADR-018): the protocol that finds the jobs in an answer, the tool that reads a job and the one
    that cancels it, and the tools that are called again instead of read.

    Which protocol names exist (`dynamics_v1`, `dynamics_pending`...) is for the code that follows jobs to say; here a protocol is a name,
    and `none` needs nothing else. Any other protocol needs a read tool. That these tools are among the server's `allowed_tools` is checked by McpServer.
    """
    protocol: str = NO_JOBS
    read_tool: Optional[str] = None
    cancel_tool: Optional[str] = None
    recall_tools: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.protocol, str) or not self.protocol.strip():
            raise InvalidValue(f"job_protocol must be a name, not {self.protocol!r}")
        for field_name, tool in (
            ("job_read_tool", self.read_tool),
            ("job_cancel_tool", self.cancel_tool),
        ):
            if tool is not None and (not isinstance(tool, str) or not tool.strip()):
                raise InvalidValue(f"{field_name} must be a tool name")
        recall = self.recall_tools
        if not isinstance(
            recall,
            (list, tuple),
        ) or any(not isinstance(
            tool,
            str,
        ) or not tool.strip() for tool in recall):
            raise InvalidValue("job_recall_tools must be a list of tool names")
        object.__setattr__(
            self,
            "recall_tools",
            tuple(recall),
        )
        if self.follows_jobs and not self.read_tool:
            raise InvalidValue(f"job_protocol {self.protocol!r} needs a job_read_tool")

    @property
    def follows_jobs(self) -> bool:
        return self.protocol != NO_JOBS

    def named_tools(self) -> List[Tuple[str, str]]:
        """(the setting, the tool) of every tool the settings name: the read tool, the cancel tool and the recall tools."""
        named = [("job_read_tool", self.read_tool), ("job_cancel_tool", self.cancel_tool)]
        named += [("job_recall_tools", tool) for tool in self.recall_tools]
        named_with_tool: List[Tuple[str, str]] = []
        for setting, tool in named:
            if tool:
                named_with_tool.append((setting, tool))
        return named_with_tool

    @classmethod
    def from_config(cls, config: Mapping[str, Any]) -> "JobSettings":
        """From the keys of a server's config: `job_protocol` (none when it is missing), `job_read_tool`, `job_cancel_tool`, `job_recall_tools`."""
        return cls(
            protocol=config.get("job_protocol", NO_JOBS),
            read_tool=config.get("job_read_tool"),
            cancel_tool=config.get("job_cancel_tool"),
            recall_tools=config.get("job_recall_tools") or (),
        )

    def to_config(self) -> Dict[str, Any]:
        """The keys a server's config has for these settings; none at all when the server has no jobs."""
        if not self.follows_jobs:
            return {}
        config: Dict[str, Any] = {"job_protocol": self.protocol, "job_read_tool": self.read_tool}
        if self.cancel_tool:
            config["job_cancel_tool"] = self.cancel_tool
        if self.recall_tools:
            config["job_recall_tools"] = list(self.recall_tools)
        return config
