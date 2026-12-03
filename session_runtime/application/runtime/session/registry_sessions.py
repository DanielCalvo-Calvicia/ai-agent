from typing import Any, List, Mapping

from session_runtime.application.ports.outbound.open_sessions_port import OpenSessionsPort
from session_runtime.application.runtime.session.session_registry import SessionRegistry


# Used by: `new_open_sessions()`.
# Path: composition_root/dependencies/session_runtime/dashboard_dependencies.py
# Used for: The sessions that are open as the dashboard may see them: it reads the registry and gives plain data (the id, the user name, the name of the
# session, whether it waits for an answer and for which profile).
class RegistrySessions(OpenSessionsPort):
    """The sessions that are open as the dashboard may see them: it reads the registry and gives plain data (the id, the user name, the name of the session, whether it waits for an
    answer and for which profile). It changes nothing and leaves out the email and the history."""

    _registry: SessionRegistry

    def __init__(self, registry: SessionRegistry) -> None:
        self._registry = registry

    def open_sessions(self) -> List[Mapping[str, Any]]:
        sessions: List[Mapping[str, Any]] = []
        for session in self._registry.all():
            waiting_for = None
            if session.pause is not None:
                waiting_for = session.pause.profile.value
            session_name = ""
            if session.name is not None:
                session_name = session.name.value
            sessions.append({
                "session_id": session.session_id.value,
                "user_name": session.user.username.value,
                "session_name": session_name,
                "waiting_for_an_answer": session.pause is not None,
                "waiting_profile": waiting_for,
            })
        return sessions
