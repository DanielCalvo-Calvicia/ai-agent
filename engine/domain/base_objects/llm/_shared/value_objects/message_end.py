from dataclasses import dataclass
from typing import Tuple

from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord
from engine.domain.base_objects.mcp.value_objects.tool_call_record import ToolCallRecord


# Used by: `UsagePort`, `UsageReporterPort`, `UsageReport`, `UsageAdapter`, `LangfuseUsageReporter`, `TelemetryUsageReporter`, `_totals_of()`, `MessageMetrics`,
# `UsageLinkAdapter`; the tests also use it.
# Path: engine/application/ports/inbound/usage_port.py, engine/application/ports/outbound/usage_reporter_port.py,
# engine/application/services/usage/usage_report.py, engine/infrastructure/inbound/session_runtime_link/routes/usage_adapter.py,
# engine/infrastructure/outbound/usage/langfuse.py, engine/infrastructure/outbound/usage/telemetry_langfuse.py,
# session_runtime/application/ports/outbound/usage_port.py, session_runtime/application/runtime/metrics/message_metrics.py and 1 more files
# Used for: How ONE message ended: its outcome, its final reply and every call it made, so a reporter can close the run of the message with the totals.
@dataclass(frozen=True)
class MessageEnd:
    """How ONE message ended: its outcome, its final reply and every call it made, so a reporter can close the run of the message with the totals.

    Holds the user's words and the reply: it goes to the trace and nowhere else, never to a log line. No tool argument and no tool answer is in it.
    """
    message: str = ""
    outcome: str = "succeeded"            # succeeded or failed
    error_code: str = ""                  # the code of the failure when the outcome is failed
    duration_ms: int = 0                  # the wall time of the whole message
    final_response: str = ""              # what was sent back to the client
    user_id: str = ""
    profile: str = ""
    flow: str = ""
    client: str = ""
    profile_hash: str = ""
    available_tools: Tuple[str, ...] = ()  # the tools the profile names (`server.tool`, or `server.*` for a whole server); empty when the profile sets no limit
    requests: Tuple[RequestRecord, ...] = ()
    tool_calls: Tuple[ToolCallRecord, ...] = ()
