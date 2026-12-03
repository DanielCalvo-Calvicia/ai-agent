from abc import ABC, abstractmethod
from typing import Any, List, Mapping


# Used by: `new_dashboard_reader()`, `new_open_sessions()`, `DashboardService`, `RegistrySessions`.
# Path: composition_root/dependencies/session_runtime/dashboard_dependencies.py, session_runtime/application/runtime/dashboard/dashboard_service.py,
# session_runtime/application/runtime/session/registry_sessions.py
# Used for: What the dashboard asks of whoever holds the sessions: which ones are open, as plain data (the id, the user name and the name of the session,
# whether it waits for an answer and for which profile; **never the email, the history or ...
class OpenSessionsPort(ABC):
    """What the dashboard asks of whoever holds the sessions: which ones are open, as plain data (the id, the user name and the name of the session, whether it waits for an answer and
    for which profile; **never the email, the history or a word of a message**). Read-only."""

    @abstractmethod
    def open_sessions(self) -> List[Mapping[str, Any]]:
        raise NotImplementedError
