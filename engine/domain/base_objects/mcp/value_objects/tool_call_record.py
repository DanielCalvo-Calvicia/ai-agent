from dataclasses import dataclass
from typing import Any, Dict, Union

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.mcp.value_objects.tool_outcome import ToolOutcome


# Used by: `ToolActivityPort`, `UsagePort`, `UsageReporterPort`, `UsageReport`, `MessageEnd`, `ToolFailures`, `UsageAdapter`, `MCPToolExecutor`,
# `LangfuseUsageReporter`, `TelemetryUsageReporter` and 4 more; the tests also use it.
# Path: engine/application/ports/inbound/tool_activity_port.py, engine/application/ports/inbound/usage_port.py,
# engine/application/ports/outbound/usage_reporter_port.py, engine/application/services/usage/usage_report.py,
# engine/domain/base_objects/llm/_shared/value_objects/message_end.py, engine/domain/base_objects/mcp/entities/tool_failures.py,
# engine/infrastructure/inbound/session_runtime_link/routes/usage_adapter.py, engine/infrastructure/outbound/mcp/execution/tool_executor.py and 7 more files
# Used for: One tool call, as the metrics and the usage report see it: the tool, how it ended, how long it took and how many tries.
@dataclass(frozen=True)
class ToolCallRecord:
    """One tool call, as the metrics and the usage report see it: the tool, how it ended, how long it took and how many tries. Never the arguments or the answer."""
    tool: str
    outcome: ToolOutcome
    duration_ms: int                  # the whole call, its retry included
    attempts: int = 1                 # 0: no call was made (no server offers the tool); 2: it was retried
    started_ns: int = 0               # wall clock (time.time_ns)
    ended_ns: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.tool, str) or not self.tool.strip():
            raise InvalidValue("A tool call record needs the name of the tool.")
        if not isinstance(self.outcome, ToolOutcome):
            raise InvalidValue(f"The outcome of a tool call must be a ToolOutcome, not {self.outcome!r}.")
        for name in ("duration_ms", "attempts", "started_ns", "ended_ns"):
            number = getattr(self, name)
            if isinstance(number, bool) or not isinstance(number, int) or number < 0:
                raise InvalidValue(f"{name} must be a whole number of zero or more, not {number!r}.")

    @classmethod
    def of(cls, tool: str, outcome: Union[ToolOutcome, str], duration_ms: int, attempts: int = 1, started_ns: int = 0, ended_ns: int = 0) -> "ToolCallRecord":
        """A record from plain values: the outcome as a member or its text."""
        return cls(
            tool,
            ToolOutcome.of(outcome),
            duration_ms,
            attempts,
            started_ns,
            ended_ns,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool": self.tool,
            "outcome": self.outcome.value,
            "duration_ms": self.duration_ms,
            "attempts": self.attempts,
        }
