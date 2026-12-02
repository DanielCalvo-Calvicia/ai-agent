from typing import Optional

from client_connection.application.ports.outbound.trace_read_port import TraceReadPort
from session_runtime.application.dtos.inbound.trace.trace_events_dto import TraceEventsDTO
from session_runtime.application.dtos.inbound.trace.trace_forgotten_dto import TraceForgottenDTO
from session_runtime.application.dtos.inbound.trace.trace_list_dto import TraceListDTO
from session_runtime.infrastructure.inbound.client_link.routes.trace_adapter import TraceLinkAdapter


# Used by: `new_trace_read_port()`.
# Path: composition_root/dependencies/client_connection/session_runtime_link_dependencies.py
# Used for: The client's trace port, answered by the runtime's trace door.
class TraceRuntimeAdapter(TraceReadPort):
    """The client's trace port, answered by the runtime's trace door. It holds no logic."""

    _door: TraceLinkAdapter

    def __init__(self, door: TraceLinkAdapter) -> None:
        self._door = door

    def list_traces(self, session_id: Optional[str]) -> TraceListDTO:
        return self._door.list_traces(session_id)

    def read_events(self, trace_id: str, after_sequence: int) -> TraceEventsDTO:
        return self._door.read_events(trace_id, after_sequence)

    def wait_for_events(self, trace_id: str, after_sequence: int, timeout_seconds: float) -> TraceEventsDTO:
        return self._door.wait_for_events(trace_id, after_sequence, timeout_seconds)

    def forget(self, trace_id: Optional[str]) -> TraceForgottenDTO:
        return self._door.forget(trace_id)
