import threading
from typing import Any, Dict, List, Mapping, Optional

from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.infrastructure.outbound.trace.helpers.cut_data import cut_data, serialized_size

MESSAGE_ENDED = "message_ended"
TRACE_TRUNCATED = "trace_truncated"
EVENT_SHARE = 4                         # one event may take at most this share of the bytes of a message


# Used by: `MemoryMessageTrace`, `MemoryTraceStore`.
# Path: session_runtime/infrastructure/outbound/trace/memory_message_trace.py, session_runtime/infrastructure/outbound/trace/memory_trace_store.py
# Used for: The kept events of ONE message and its bounds.
class TraceRecord:
    """The kept events of ONE message and its bounds. `append` gives the next sequence number, the milliseconds since the message began, cuts a value that is too long (and marks it)
    and stops at the byte limit of the message with one `trace_truncated` marker; the `message_ended` event is always kept and closes the message. It never waits for a reader: a
    reader asks later, with the sequence number it has."""

    trace_id: str
    session_id: str
    profile: str
    started_at: str
    _clock: ClockPort
    _condition: threading.Condition
    _started_monotonic: float
    _limit_bytes: int
    _bytes_used: int
    _events: List[Dict[str, Any]]
    _last_sequence: int
    _ended: bool
    _truncated: bool

    def __init__(self, trace_id: str, session_id: str, profile: str, clock: ClockPort, condition: threading.Condition, limit_bytes: int) -> None:
        self.trace_id = trace_id
        self.session_id = session_id
        self.profile = profile
        self.started_at = clock.now().isoformat()
        self._clock = clock
        self._condition = condition
        self._started_monotonic = clock.monotonic()
        self._limit_bytes = limit_bytes
        self._bytes_used = 0
        self._events = []
        self._last_sequence = 0
        self._ended = False
        self._truncated = False

    def append(self, event_type: str, node: str, given_data: Optional[Mapping[str, Any]], step: str, attempt: int) -> None:
        with self._condition:
            if self._ended:
                return
            milliseconds = round((self._clock.monotonic() - self._started_monotonic) * 1000)
            event_data, was_cut = cut_data(
                given_data or {},
                self._limit_bytes // EVENT_SHARE,
            )
            event = {
                "trace_id": self.trace_id,
                "sequence": self._last_sequence + 1,
                "milliseconds": max(0, milliseconds),
                "event_type": event_type,
                "step": step,
                "attempt": attempt,
                "node": node,
                "data": event_data,
            }
            size = serialized_size(event)
            closes_the_message = event_type == MESSAGE_ENDED
            fits = self._bytes_used + size <= self._limit_bytes
            if fits or closes_the_message:
                self._store(event, size)
                if closes_the_message:
                    self._ended = True
            elif not self._truncated:
                self._truncated = True
                marker = dict(event)
                marker["event_type"] = TRACE_TRUNCATED
                marker["data"] = {
                    "limit_bytes": self._limit_bytes,
                    "dropped_from": event_type,
                }
                self._store(
                    marker,
                    serialized_size(marker),
                )
            self._condition.notify_all()

    def events_after(self, after_sequence: int) -> Dict[str, Any]:
        with self._condition:
            events = []
            for event in self._events:
                if event["sequence"] > after_sequence:
                    events.append(event)
            return {
                "events": events,
                "ended": self._ended,
                "last_sequence": self._last_sequence,
            }

    def has_news_after(self, after_sequence: int) -> bool:
        with self._condition:
            return self._ended or self._last_sequence > after_sequence

    def summary(self) -> Dict[str, Any]:
        with self._condition:
            status = "running"
            if self._ended:
                status = "ended"
            return {
                "trace_id": self.trace_id,
                "session_id": self.session_id,
                "profile": self.profile,
                "started_at": self.started_at,
                "status": status,
                "event_count": len(self._events),
            }

    def _store(self, event: Dict[str, Any], size: int) -> None:
        self._events.append(event)
        self._last_sequence = event["sequence"]
        self._bytes_used += size
