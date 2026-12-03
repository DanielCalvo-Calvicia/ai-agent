from session_runtime.application.ports.outbound.message_trace_port import MessageTracePort
from session_runtime.application.ports.outbound.trace_port import TracePort
from session_runtime.application.runtime.trace.silent_message_trace import SilentMessageTrace


# Used by: no other production code; only the tests use it.
# Path: session_runtime/infrastructure/outbound/trace/no_trace.py (defined here, not used by another file)
# Used for: The trace when the traces switch is off: no store, no lock, no copy of any data.
class NoTrace(TracePort):
    """The trace when the traces switch is off: no store, no lock, no copy of any data. Every message gets a trace that is never active."""

    def begin(self, trace_id: str, session_id: str, profile: str) -> MessageTracePort:
        return SilentMessageTrace(trace_id)
