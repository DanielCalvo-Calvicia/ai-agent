from client_connection.application.ports.outbound.session_runtime_port import SessionRuntimePort
from composition_root.dependencies.client_connection.session_runtime_link_dependencies import new_session_runtime_port
from session_runtime.infrastructure.inbound.client_link.session_adapter import SessionLinkAdapter


def session_runtime_port(door: SessionLinkAdapter) -> SessionRuntimePort:
    """The client's port to the session runtime, answered by the runtime's session door."""
    return new_session_runtime_port(door)
