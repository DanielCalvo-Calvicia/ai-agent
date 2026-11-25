from session_runtime.application.ports.inbound.session_port import SessionInboundPort
from session_runtime.infrastructure.inbound.client_link.session_adapter import SessionLinkAdapter


def new_session_link(service: SessionInboundPort) -> SessionLinkAdapter:
    return SessionLinkAdapter(service)
