from typing import Any, Mapping, Optional

from session_runtime.application.dtos.inbound.trace.trace_event_dto import TraceEventDTO
from session_runtime.application.dtos.inbound.trace.trace_events_dto import TraceEventsDTO
from session_runtime.application.dtos.inbound.trace.trace_forgotten_dto import TraceForgottenDTO
from session_runtime.application.dtos.inbound.trace.trace_list_dto import TraceListDTO
from session_runtime.application.dtos.inbound.trace.trace_summary_dto import TraceSummaryDTO
from session_runtime.application.ports.inbound.trace_reader_port import TraceReaderPort
from session_runtime.application.ports.outbound.trace_store_port import TraceStorePort


# Used by: `new_trace_reader()`; the tests also use it.
# Path: composition_root/dependencies/session_runtime/trace_dependencies.py
# Used for: What the client reads of the traces: it asks the store and gives the answers as the client's own plain data.
class TraceReaderService(TraceReaderPort):
    """What the client reads of the traces: it asks the store and gives the answers as the client's own plain data. It keeps nothing and never makes a writer wait."""

    _store: TraceStorePort

    def __init__(self, store: TraceStorePort) -> None:
        self._store = store

    def list_traces(self, session_id: Optional[str]) -> TraceListDTO:
        summaries = []
        for summary in self._store.list_traces(session_id):
            summaries.append(TraceSummaryDTO(
                trace_id=str(summary["trace_id"]),
                session_id=str(summary["session_id"]),
                profile=str(summary["profile"]),
                started_at=str(summary["started_at"]),
                status=str(summary["status"]),
                event_count=int(summary["event_count"]),
            ))
        return TraceListDTO(tuple(summaries))

    def read_events(self, trace_id: str, after_sequence: int) -> TraceEventsDTO:
        return self._events_of(
            trace_id,
            self._store.events_after(trace_id, after_sequence),
        )

    def wait_for_events(self, trace_id: str, after_sequence: int, timeout_seconds: float) -> TraceEventsDTO:
        return self._events_of(
            trace_id,
            self._store.wait_for_events(trace_id, after_sequence, timeout_seconds),
        )

    def forget(self, trace_id: Optional[str]) -> TraceForgottenDTO:
        return TraceForgottenDTO(self._store.forget(trace_id))

    @staticmethod
    def _events_of(trace_id: str, answer: Optional[Mapping[str, Any]]) -> TraceEventsDTO:
        if answer is None:
            return TraceEventsDTO(
                trace_id=trace_id,
                found=False,
                ended=False,
                last_sequence=0,
            )
        events = []
        for event in answer["events"]:
            events.append(TraceEventDTO(
                trace_id=str(event["trace_id"]),
                sequence=int(event["sequence"]),
                milliseconds=int(event["milliseconds"]),
                event_type=str(event["event_type"]),
                step=str(event["step"]),
                attempt=int(event["attempt"]),
                node=str(event["node"]),
                data=event["data"],
            ))
        return TraceEventsDTO(
            trace_id=trace_id,
            found=True,
            ended=bool(answer["ended"]),
            last_sequence=int(answer["last_sequence"]),
            events=tuple(events),
        )
