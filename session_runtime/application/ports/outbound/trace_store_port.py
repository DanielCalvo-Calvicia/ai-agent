from abc import ABC, abstractmethod
from typing import Any, List, Mapping, Optional


# Used by: `new_trace_reader()`, `TraceReaderService`, `MemoryTraceStore`.
# Path: composition_root/dependencies/session_runtime/trace_dependencies.py, session_runtime/application/runtime/trace/trace_reader_service.py,
# session_runtime/infrastructure/outbound/trace/memory_trace_store.py
# Used for: What the runtime reads back of the traces it kept: the messages, the events of one of them after a sequence number, a wait for new events and the
# deletion.
class TraceStorePort(ABC):
    """What the runtime reads back of the traces it kept: the messages, the events of one of them after a sequence number, a wait for new events and the deletion. Every answer is
    plain data (the events are dictionaries of the shape of `TraceEventDTO`); a reader never makes a writer wait."""

    @abstractmethod
    def list_traces(self, session_id: Optional[str]) -> List[Mapping[str, Any]]:
        """The summaries of the kept messages, newest first; only those of one session when `session_id` is given."""
        raise NotImplementedError

    @abstractmethod
    def events_after(self, trace_id: str, after_sequence: int) -> Optional[Mapping[str, Any]]:
        """The events of a message with a sequence number above `after_sequence`, whether it has ended and its last sequence number; None when no such message is kept."""
        raise NotImplementedError

    @abstractmethod
    def wait_for_events(self, trace_id: str, after_sequence: int, timeout_seconds: float) -> Optional[Mapping[str, Any]]:
        """Like `events_after`, but waits up to `timeout_seconds` for a new event, for the end of the message or for the message to begin; None when it never did."""
        raise NotImplementedError

    @abstractmethod
    def forget(self, trace_id: Optional[str]) -> int:
        """Forgets one message, or every message when `trace_id` is None; how many were forgotten."""
        raise NotImplementedError
