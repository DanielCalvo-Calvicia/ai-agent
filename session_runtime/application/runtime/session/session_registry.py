import threading
from typing import Dict, List, Optional

from session_runtime.domain.base_objects.session_objects.session.session import Session


# Used by: `create_app()`, `dashboard_container()`, `session_service()`, `new_open_sessions()`, `new_session_service()`, `MessageService`, `RegistrySessions`,
# `SessionService`; the tests also use it.
# Path: composition_root/containers/service_container.py, composition_root/containers/session_runtime/dashboard_container.py,
# composition_root/containers/session_runtime/services_container.py, composition_root/dependencies/session_runtime/dashboard_dependencies.py,
# composition_root/dependencies/session_runtime/session_dependencies.py, session_runtime/application/runtime/session/message_service.py,
# session_runtime/application/runtime/session/registry_sessions.py, session_runtime/application/runtime/session/session_service.py
# Used for: The started sessions, in memory (lost when the service restarts).
class SessionRegistry:
    """The started sessions, in memory (lost when the service restarts). The HTTP layer serves the messages from a pool of threads, so the dictionary is behind a lock (the old
    one was a plain dict). A session holds the user's words and personal data: nothing here logs one."""

    _sessions: Dict[str, Session]
    _lock: threading.Lock

    def __init__(self) -> None:
        self._sessions = {}
        self._lock = threading.Lock()

    def add(self, session: Session) -> None:
        with self._lock:
            self._sessions[session.session_id.value] = session

    def get(self, session_id: str) -> Optional[Session]:
        with self._lock:
            return self._sessions.get(session_id)

    def all(self) -> List[Session]:
        """The sessions that are open, as a new list (the dashboard reads them; nothing here changes)."""
        with self._lock:
            return list(self._sessions.values())

    def remove(self, session_id: str) -> bool:
        """Whether there was one to remove."""
        with self._lock:
            return self._sessions.pop(session_id, None) is not None
