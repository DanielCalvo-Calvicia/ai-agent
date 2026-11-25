from composition_root.dependencies.session_runtime.client_link_dependencies import new_session_link
from session_runtime.application.ports.inbound.session_port import SessionInboundPort
from session_runtime.infrastructure.inbound.client_link.session_adapter import SessionLinkAdapter


def client_link(service: SessionInboundPort) -> SessionLinkAdapter:
    """The door of the session runtime the client calls: the session service behind the adapter that checks the call and passes it on."""
    return new_session_link(service)
