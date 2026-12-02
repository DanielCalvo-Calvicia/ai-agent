from typing import Optional

from session_runtime.application.dtos.inbound.trace.trace_events_dto import TraceEventsDTO
from session_runtime.application.dtos.inbound.trace.trace_forgotten_dto import TraceForgottenDTO
from session_runtime.application.dtos.inbound.trace.trace_list_dto import TraceListDTO
from session_runtime.application.ports.inbound.trace_reader_port import TraceReaderPort
from session_runtime.infrastructure.inbound.client_link.helpers.require_type import require_type


# Used by: `TraceRuntimeAdapter`, `trace_read_port()`, `new_trace_read_port()`, `new_trace_link()`, `ClientLinkHandler`; the tests also use it.
# Path: client_connection/infrastructure/outbound/session_runtime_link/trace_adapter.py,
# composition_root/containers/client_connection/session_runtime_link_container.py,
# composition_root/dependencies/client_connection/session_runtime_link_dependencies.py,
# composition_root/dependencies/session_runtime/client_link_dependencies.py, session_runtime/infrastructure/inbound/client_link/client_link_handler.py
# Used for: The door the client calls to read the traces (only when the traces switch is on).
class TraceLinkAdapter:
    """The door the client calls to read the traces (only when the traces switch is on). It checks that the ids and the numbers are of the right type and passes the call to the port;
    it holds no logic."""

    _port: TraceReaderPort

    def __init__(self, port: TraceReaderPort) -> None:
        self._port = port

    def list_traces(self, session_id: Optional[str]) -> TraceListDTO:
        if session_id is not None:
            require_type(session_id, str, "The session id of a trace filter is a text.")
        return self._port.list_traces(session_id)

    def read_events(self, trace_id: str, after_sequence: int) -> TraceEventsDTO:
        self._check(trace_id, after_sequence)
        return self._port.read_events(trace_id, after_sequence)

    def wait_for_events(self, trace_id: str, after_sequence: int, timeout_seconds: float) -> TraceEventsDTO:
        self._check(trace_id, after_sequence)
        require_type(
            timeout_seconds,
            (int, float),
            "The time to wait for events is a number of seconds.",
        )
        return self._port.wait_for_events(trace_id, after_sequence, timeout_seconds)

    def forget(self, trace_id: Optional[str]) -> TraceForgottenDTO:
        if trace_id is not None:
            require_type(trace_id, str, "The id of a trace is a text.")
        return self._port.forget(trace_id)

    @staticmethod
    def _check(trace_id: str, after_sequence: int) -> None:
        require_type(trace_id, str, "The id of a trace is a text.")
        require_type(after_sequence, int, "The sequence number of a trace is a whole number.")
