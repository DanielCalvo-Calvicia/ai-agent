from typing import Any, Mapping, Optional

from session_runtime.application.ports.outbound.message_trace_port import MessageTracePort


# Used by: `FlowTrace`, `NoTrace`.
# Path: session_runtime/application/runtime/trace/flow_trace.py, session_runtime/infrastructure/outbound/trace/no_trace.py
# Used for: The trace of a message when nobody records: it is never active and keeps nothing.
class SilentMessageTrace(MessageTracePort):
    """The trace of a message when nobody records: it is never active and keeps nothing. Every message has one when the traces switch is off, so the code that emits never asks
    whether a trace exists."""

    _trace_id: str

    def __init__(self, trace_id: str) -> None:
        self._trace_id = trace_id

    @property
    def trace_id(self) -> str:
        return self._trace_id

    @property
    def active(self) -> bool:
        return False

    def emit(self, event_type: str, node: str, event_data: Optional[Mapping[str, Any]] = None, step: str = "", attempt: int = 0) -> None:
        return None
