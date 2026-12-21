from dataclasses import dataclass
from typing import Optional


# Used by: `UsagePort`, `UsageReporterPort`, `UsageReport`, `UsageAdapter`, `LangfuseUsageReporter`, `_run_metadata()`, `_tags()`, `TelemetryUsageReporter`,
# `_duration_ms_of_call()`, `_trace_name()` and 2 more; the tests also use it.
# Path: engine/application/ports/inbound/usage_port.py, engine/application/ports/outbound/usage_reporter_port.py,
# engine/application/services/usage/usage_report.py, engine/infrastructure/inbound/session_runtime_link/routes/usage_adapter.py,
# engine/infrastructure/outbound/usage/langfuse.py, engine/infrastructure/outbound/usage/telemetry_langfuse.py,
# session_runtime/application/ports/outbound/usage_port.py, session_runtime/application/runtime/metrics/message_metrics.py and 1 more files
# Used for: What went in and out of one LLM call, and what the user asked in the message it belongs to.
@dataclass(frozen=True)
class CallDetails:
    """What went in and out of one LLM call, and what the user asked in the message it belongs to.

    Holds the user's words and the texts of the call: it goes to the trace and nowhere else, never to a log line.
    """
    message: str = ""
    input_text: Optional[str] = None
    output_text: Optional[str] = None
    started_ns: Optional[int] = None     # wall clock of the first attempt (time.time_ns)
    ended_ns: Optional[int] = None        # wall clock of the answer that was used
    profile: str = ""                     # what the message runs: shown in the trace, never a token or an input
    flow: str = ""
    client: str = ""
    profile_hash: str = ""
    user_id: str = ""                    # who asked: shown as the user of the trace
