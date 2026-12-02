from typing import Any, Mapping, Optional, Sequence

from session_runtime.application.ports.outbound.message_trace_port import MessageTracePort
from session_runtime.application.runtime.trace.helpers.redact_data import redact_data


# Used by: `RedactingTrace`.
# Path: session_runtime/application/runtime/trace/redacting_trace.py
# Used for: The trace of one message with the secrets taken out of every event before it reaches the store (so a secret is never stored).
class RedactingMessageTrace(MessageTracePort):
    """The trace of one message with the secrets taken out of every event before it reaches the store (so a secret is never stored). It adds nothing else."""

    _inner: MessageTracePort
    _secret_values: Sequence[str]

    def __init__(self, inner: MessageTracePort, secret_values: Sequence[str]) -> None:
        self._inner = inner
        self._secret_values = secret_values

    @property
    def trace_id(self) -> str:
        return self._inner.trace_id

    @property
    def active(self) -> bool:
        return self._inner.active

    def emit(self, event_type: str, node: str, event_data: Optional[Mapping[str, Any]] = None, step: str = "", attempt: int = 0) -> None:
        if not self._inner.active:
            return
        self._inner.emit(
            event_type,
            node,
            redact_data(event_data or {}, self._secret_values),
            step,
            attempt,
        )
