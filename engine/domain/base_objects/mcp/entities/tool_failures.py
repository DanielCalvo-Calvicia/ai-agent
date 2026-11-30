from dataclasses import dataclass, field
from typing import List

from engine.domain.base_objects.mcp.value_objects.tool_call_record import ToolCallRecord


# Used by: `ContextToolActivity`; the tests also use it.
# Path: session_runtime/application/runtime/tools/context_tool_activity.py
# Used for: What one attempt of a step learned about its tool calls: did one end in a failure that asking again cannot fix, and which calls were made.
@dataclass
class ToolFailures:
    """What one attempt of a step learned about its tool calls: did one end in a failure that asking again cannot fix, and which calls were made.

    It collects while the attempt runs, so it is not frozen. How it reaches the code that makes the calls (the old one used a context variable)
    is the application's business; here it is the data and the two things that can happen to it.
    """
    final: bool = False
    calls: List[ToolCallRecord] = field(default_factory=list)

    def report_final(self) -> None:
        """A tool call failed for good: its own retry, if it deserved one, is spent."""
        self.final = True

    def add_call(self, call: ToolCallRecord) -> None:
        self.calls.append(call)
