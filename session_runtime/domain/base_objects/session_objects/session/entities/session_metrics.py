from dataclasses import dataclass, field
from typing import List

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord
from engine.domain.base_objects.mcp.value_objects.tool_call_record import ToolCallRecord


# Used by: `MessageMetrics`; the tests also use it.
# Path: session_runtime/application/runtime/metrics/message_metrics.py
# Used for: The records of the calls made while a session runs, in order: one RequestRecord per LLM call and one ToolCallRecord per MCP tool call.
@dataclass
class SessionMetrics:
    """The records of the calls made while a session runs, in order: one RequestRecord per LLM call and one ToolCallRecord per MCP tool call.

    DATA only. The roll-ups (the tokens by profile, flow, step or model, the durations, the cost of a message) are `operations/metrics` (T-09.9); the
    usage report, the clock, the lock and the log line of each call belong to the application. No record holds a tool argument, a tool answer, a token
    of a client or the words of the user.
    """
    request_log: List[RequestRecord] = field(default_factory=list)
    tool_calls: List[ToolCallRecord] = field(default_factory=list)

    def add_request(self, record: RequestRecord) -> None:
        if not isinstance(record, RequestRecord):
            raise InvalidValue(f"A request log holds RequestRecords, not {record!r}.")
        self.request_log.append(record)

    def add_tool_call(self, call: ToolCallRecord) -> None:
        if not isinstance(call, ToolCallRecord):
            raise InvalidValue(f"The tool calls are ToolCallRecords, not {call!r}.")
        self.tool_calls.append(call)
