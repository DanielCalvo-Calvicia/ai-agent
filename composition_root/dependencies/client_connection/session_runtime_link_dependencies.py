from client_connection.application.ports.outbound.session_runtime_port import SessionRuntimePort
from client_connection.infrastructure.outbound.session_runtime_link.session_runtime_adapter import SessionRuntimeAdapter
from session_runtime.infrastructure.inbound.client_link.session_adapter import SessionLinkAdapter


def new_session_runtime_port(door: SessionLinkAdapter) -> SessionRuntimePort:
    return SessionRuntimeAdapter(door)
