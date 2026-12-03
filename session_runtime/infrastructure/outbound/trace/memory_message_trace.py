from typing import Any, Mapping, Optional

from session_runtime.application.ports.outbound.message_trace_port import MessageTracePort
from session_runtime.infrastructure.outbound.trace.trace_record import TraceRecord


# Used by: `MemoryTraceStore`.
# Path: session_runtime/infrastructure/outbound/trace/memory_trace_store.py
# Used for: The trace of one message kept in memory: every event goes into its record.
class MemoryMessageTrace(MessageTracePort):
    """The trace of one message kept in memory: every event goes into its record. A failure to record never reaches the message (the record is plain memory, so there is nothing
    that can fail but a value that cannot be written as JSON, which is written as its text)."""

    _record: TraceRecord

    def __init__(self, record: TraceRecord) -> None:
        self._record = record

    @property
    def trace_id(self) -> str:
        return self._record.trace_id

    @property
    def active(self) -> bool:
        return True

    def emit(self, event_type: str, node: str, event_data: Optional[Mapping[str, Any]] = None, step: str = "", attempt: int = 0) -> None:
        self._record.append(event_type, node, event_data, step, attempt)
