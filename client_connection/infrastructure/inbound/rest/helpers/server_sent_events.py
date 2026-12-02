"""How a trace is written for the client: the events as JSON (the wire names of PR-007: `seq`, `t_ms`, `type`) and as server-sent events."""
import json
from typing import Any, Dict

from session_runtime.application.dtos.inbound.trace.trace_event_dto import TraceEventDTO
from session_runtime.application.dtos.inbound.trace.trace_events_dto import TraceEventsDTO
from session_runtime.application.dtos.inbound.trace.trace_list_dto import TraceListDTO

KEEP_ALIVE = ": keep-alive\n\n"


def event_to_wire(event: TraceEventDTO) -> Dict[str, Any]:
    """One event as the client reads it: `trace_id`, `seq`, `t_ms`, `type`, `step`, `attempt`, `node` and `data`."""
    return {
        "trace_id": event.trace_id,
        "seq": event.sequence,
        "t_ms": event.milliseconds,
        "type": event.event_type,
        "step": event.step,
        "attempt": event.attempt,
        "node": event.node,
        "data": event.data,
    }


def events_to_wire(answer: TraceEventsDTO) -> Dict[str, Any]:
    """The events of a message after a sequence number: whether it ended, its last sequence number and the events."""
    events = []
    for event in answer.events:
        events.append(event_to_wire(event))
    return {
        "trace_id": answer.trace_id,
        "ended": answer.ended,
        "last_seq": answer.last_sequence,
        "events": events,
    }


def traces_to_wire(listing: TraceListDTO) -> Dict[str, Any]:
    """The kept messages, newest first."""
    traces = []
    for summary in listing.traces:
        traces.append({
            "trace_id": summary.trace_id,
            "session_id": summary.session_id,
            "profile": summary.profile,
            "started_at": summary.started_at,
            "status": summary.status,
            "events": summary.event_count,
        })
    return {"traces": traces}


def event_message(event: TraceEventDTO) -> str:
    """One event as a server-sent event: its sequence number is the `id` (a client that reconnects sends it back as `Last-Event-ID`) and the JSON of the event is the data."""
    return f"id: {event.sequence}\ndata: {json.dumps(event_to_wire(event), ensure_ascii=False, default=str)}\n\n"


def named_message(name: str, payload: Dict[str, Any]) -> str:
    """A server-sent event with a name (`end`, `lost`): the stream says it closes, or that the message was forgotten while it was read."""
    return f"event: {name}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
