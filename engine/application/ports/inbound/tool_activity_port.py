from abc import ABC, abstractmethod
from typing import Optional

from engine.application.dtos.outbound.tools import ToolCallRecord


# Used by: `CapabilitiesContainer`, `McpAdapters`, `new_mcp()`, `MCPToolExecutor`; the tests also use it.
# Path: composition_root/containers/engine/capabilities_container.py, composition_root/containers/engine/mcp_adapters.py,
# composition_root/dependencies/engine/mcp_dependencies.py, engine/infrastructure/outbound/mcp/execution/tool_executor.py
# Used for: What the MCP adapter tells the step that is running while a tool is called, and what it asks it: the calls made, a failure that asking again cannot
# fix, and how long the message may still wait for tools.
class ToolActivityPort(ABC):
    """What the MCP adapter tells the step that is running while a tool is called, and what it asks it: the calls made, a failure that asking again cannot
    fix, and how long the message may still wait for tools. The Vercel SDK runs the tool loop INSIDE `ask()`, so a step cannot see the tool answers any
    other way. Nothing happens when no step is watching. It never carries an argument or an answer of a tool."""

    @abstractmethod
    def report_call(self, call: ToolCallRecord) -> None:
        """One tool call ended: its name, how it ended, how long it took and how many tries."""
        raise NotImplementedError

    @abstractmethod
    def report_final_failure(self) -> None:
        """A tool call failed for good (its own retry, if it deserved one, is spent): asking the model again would call the tool again."""
        raise NotImplementedError

    @abstractmethod
    def remaining_wait_seconds(self) -> Optional[float]:
        """Seconds the tool calls of this message may still wait; None when no budget is set (no limit)."""
        raise NotImplementedError

    @abstractmethod
    def spend_wait_seconds(self, seconds: float) -> None:
        """Takes `seconds` off the budget of this message (nothing when no budget is set)."""
        raise NotImplementedError
