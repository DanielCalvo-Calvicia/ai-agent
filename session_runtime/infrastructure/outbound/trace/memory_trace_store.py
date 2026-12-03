import threading
import time
from collections import OrderedDict
from typing import Any, List, Mapping, Optional

from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.application.ports.outbound.message_trace_port import MessageTracePort
from session_runtime.application.ports.outbound.trace_port import TracePort
from session_runtime.application.ports.outbound.trace_store_port import TraceStorePort
from session_runtime.infrastructure.outbound.trace.memory_message_trace import MemoryMessageTrace
from session_runtime.infrastructure.outbound.trace.trace_record import TraceRecord


# Used by: `new_trace_store()`; the tests also use it.
# Path: composition_root/dependencies/session_runtime/trace_dependencies.py
# Used for: The traces of the last messages, in memory and lost on restart (ADR-023): at most `max_messages` messages (the oldest is dropped) and at most
# `max_bytes_per_message` bytes in each.
class MemoryTraceStore(TracePort, TraceStorePort):
    """The traces of the last messages, in memory and lost on restart (ADR-023): at most `max_messages` messages (the oldest is dropped) and at most `max_bytes_per_message` bytes in
    each. One lock and one condition guard the store; a writer appends and signals and never waits for a reader; a reader asks with the sequence number it has, so one that comes late
    gets what it missed and one that never comes changes nothing. The same request id used twice is kept as `<id>.2`, `<id>.3`."""

    _clock: ClockPort
    _max_messages: int
    _max_bytes_per_message: int
    _condition: threading.Condition
    _records: "OrderedDict[str, TraceRecord]"

    def __init__(self, clock: ClockPort, max_messages: int, max_bytes_per_message: int) -> None:
        self._clock = clock
        self._max_messages = max_messages
        self._max_bytes_per_message = max_bytes_per_message
        self._condition = threading.Condition()
        self._records = OrderedDict()

    def begin(self, trace_id: str, session_id: str, profile: str) -> MessageTracePort:
        with self._condition:
            key = self._free_key(trace_id)
            record = TraceRecord(
                key,
                session_id,
                profile,
                self._clock,
                self._condition,
                self._max_bytes_per_message,
            )
            self._records[key] = record
            while len(self._records) > self._max_messages:
                self._records.popitem(last=False)
            self._condition.notify_all()
        return MemoryMessageTrace(record)

    def list_traces(self, session_id: Optional[str]) -> List[Mapping[str, Any]]:
        with self._condition:
            records = list(self._records.values())
        summaries: List[Mapping[str, Any]] = []
        for record in reversed(records):
            if session_id is None or record.session_id == session_id:
                summaries.append(record.summary())
        return summaries

    def events_after(self, trace_id: str, after_sequence: int) -> Optional[Mapping[str, Any]]:
        with self._condition:
            record = self._records.get(trace_id)
        if record is None:
            return None
        return record.events_after(after_sequence)

    def wait_for_events(self, trace_id: str, after_sequence: int, timeout_seconds: float) -> Optional[Mapping[str, Any]]:
        deadline = time.monotonic() + max(0.0, timeout_seconds)
        with self._condition:
            while True:
                record = self._records.get(trace_id)
                if record is not None and record.has_news_after(after_sequence):
                    break
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                self._condition.wait(remaining)
        return self.events_after(trace_id, after_sequence)

    def forget(self, trace_id: Optional[str]) -> int:
        with self._condition:
            if trace_id is None:
                forgotten = len(self._records)
                self._records.clear()
            elif trace_id in self._records:
                del self._records[trace_id]
                forgotten = 1
            else:
                forgotten = 0
            self._condition.notify_all()
        return forgotten

    def _free_key(self, trace_id: str) -> str:
        if trace_id not in self._records:
            return trace_id
        number = 2
        while f"{trace_id}.{number}" in self._records:
            number += 1
        return f"{trace_id}.{number}"
