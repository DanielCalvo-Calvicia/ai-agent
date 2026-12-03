from typing import Sequence

from session_runtime.application.ports.outbound.message_trace_port import MessageTracePort
from session_runtime.application.ports.outbound.trace_port import TracePort
from session_runtime.application.runtime.trace.redacting_message_trace import RedactingMessageTrace


# Used by: `new_redacting_trace()`; the tests also use it.
# Path: composition_root/dependencies/session_runtime/trace_dependencies.py
# Used for: The trace with the secrets taken out: every message it begins redacts its events (`redact_data`) before the store keeps them.
class RedactingTrace(TracePort):
    """The trace with the secrets taken out: every message it begins redacts its events (`redact_data`) before the store keeps them. The secret values are the admin token and the
    values of the variables named like a key or an address, given by the composition root."""

    _inner: TracePort
    _secret_values: Sequence[str]

    def __init__(self, inner: TracePort, secret_values: Sequence[str]) -> None:
        self._inner = inner
        self._secret_values = secret_values

    def begin(self, trace_id: str, session_id: str, profile: str) -> MessageTracePort:
        return RedactingMessageTrace(
            self._inner.begin(trace_id, session_id, profile),
            self._secret_values,
        )
