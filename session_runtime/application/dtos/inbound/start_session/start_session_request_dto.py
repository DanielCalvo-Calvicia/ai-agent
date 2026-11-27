from typing import Optional

from session_runtime.application.dtos.inbound.base.base_request_dto import BaseRequestDTO


# Used by: `SessionRuntimePort`, `SessionRoutes`, `SessionRuntimeAdapter`, `SessionInboundPort`, `SessionService`, `SessionLinkAdapter`; the tests also use it.
# Path: client_connection/application/ports/outbound/session_runtime_port.py, client_connection/infrastructure/inbound/rest/routes/session_routes.py,
# client_connection/infrastructure/outbound/session_runtime_link/session_runtime_adapter.py, session_runtime/application/ports/inbound/session_port.py,
# session_runtime/application/runtime/session/session_service.py, session_runtime/infrastructure/inbound/client_link/routes/session_adapter.py
# Used for: the body of `POST /session/start`: who starts the session.
class StartSessionRequestDTO(BaseRequestDTO):
    username: str
    email: Optional[str] = None
    # Name of the chat, like the title of a chat in an online LLM. Its messages are grouped under it in Langfuse.
    session_name: Optional[str] = None
