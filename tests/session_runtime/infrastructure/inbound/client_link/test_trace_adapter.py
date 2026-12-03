"""T-13.3: the door the client calls to read the traces checks the types of what it is given and passes the call on; it holds no logic."""
import pytest

from session_runtime.application.dtos.inbound.trace.trace_events_dto import TraceEventsDTO
from session_runtime.application.dtos.inbound.trace.trace_forgotten_dto import TraceForgottenDTO
from session_runtime.application.dtos.inbound.trace.trace_list_dto import TraceListDTO
from session_runtime.application.ports.inbound.trace_reader_port import TraceReaderPort
from session_runtime.infrastructure.inbound.client_link.routes.trace_adapter import TraceLinkAdapter


class RecordingReader(TraceReaderPort):
    calls: list

    def __init__(self):
        self.calls = []

    def list_traces(self, session_id):
        self.calls.append(("list", session_id))
        return TraceListDTO()

    def read_events(self, trace_id, after_sequence):
        self.calls.append(("read", trace_id, after_sequence))
        return TraceEventsDTO(trace_id, True, False, 0)

    def wait_for_events(self, trace_id, after_sequence, timeout_seconds):
        self.calls.append(("wait", trace_id, after_sequence, timeout_seconds))
        return TraceEventsDTO(trace_id, True, False, 0)

    def forget(self, trace_id):
        self.calls.append(("forget", trace_id))
        return TraceForgottenDTO(0)


def test_the_calls_reach_the_port_unchanged():
    reader = RecordingReader()
    door = TraceLinkAdapter(reader)
    door.list_traces(None)
    door.list_traces("s-1")
    door.read_events("m-1", 3)
    door.wait_for_events("m-1", 3, 1.5)
    door.wait_for_events("m-1", 3, 2)
    door.forget(None)
    door.forget("m-1")
    assert reader.calls == [
        ("list", None),
        ("list", "s-1"),
        ("read", "m-1", 3),
        ("wait", "m-1", 3, 1.5),
        ("wait", "m-1", 3, 2),
        ("forget", None),
        ("forget", "m-1"),
    ]


@pytest.mark.parametrize(
    "method_name, arguments",
    [
        ("list_traces", (5,)),
        ("read_events", (5, 0)),
        ("read_events", ("m-1", "0")),
        ("wait_for_events", ("m-1", 0, "soon")),
        ("wait_for_events", (None, 0, 1)),
        ("forget", (7,)),
    ],
)
def test_a_call_with_the_wrong_type_is_refused_before_it_reaches_the_port(method_name, arguments):
    reader = RecordingReader()
    door = TraceLinkAdapter(reader)
    with pytest.raises(TypeError):
        getattr(door, method_name)(*arguments)
    assert reader.calls == []
