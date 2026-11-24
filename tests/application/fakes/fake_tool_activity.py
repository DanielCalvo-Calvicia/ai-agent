from typing import List, Optional

from engine.application.dtos.outbound.tools import ToolCallRecord
from engine.application.ports.inbound.tool_activity_port import ToolActivityPort


class FakeToolActivity(ToolActivityPort):
    """Records what an MCP adapter reports; `budget` is the wait that is left (None: no limit)."""

    calls: List[ToolCallRecord]
    final_failures: int
    budget: Optional[float]

    def __init__(self, budget: Optional[float] = None) -> None:
        self.calls = []
        self.final_failures = 0
        self.budget = budget

    def report_call(self, call: ToolCallRecord) -> None:
        self.calls.append(call)

    def report_final_failure(self) -> None:
        self.final_failures += 1

    def remaining_wait_seconds(self) -> Optional[float]:
        return self.budget

    def spend_wait_seconds(self, seconds: float) -> None:
        if self.budget is not None:
            self.budget = max(
                0.0,
                self.budget - max(0.0, seconds),
            )
