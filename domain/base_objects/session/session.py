from dataclasses import dataclass, field
from typing import List, Optional

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.flow.entities.paused_run import PausedRun
from domain.base_objects.llm.request.message import Message
from domain.base_objects.llm.response.response import Response
from domain.base_objects.session.entities.history import History
from domain.base_objects.session.entities.pause import Pause
from domain.base_objects.session.value_objects.history_limit import HistoryLimit
from domain.base_objects.session.value_objects.session_id import SessionId
from domain.base_objects.session.value_objects.session_name import SessionName
from domain.base_objects.user.user import User


@dataclass
class Session:
    """One started session: who it belongs to, the last requests it remembers and, when a run stopped to ask the user something, the question it waits for.

    The aggregate the service keeps in memory (lost on restart). Its parts are objects: the `User`, the `History` and the `Pause` (the old session had the
    pause as three loose fields). The rule that says what a message does to the waiting question is `helpers/resolve_pause.py`. Personal data and the
    user's words live here: no log line, metric or span holds a Session.
    """
    session_id: SessionId
    user: User
    name: Optional[SessionName] = None
    history: History = field(default_factory=History)
    pause: Optional[Pause] = None

    def __post_init__(self) -> None:
        if not isinstance(self.session_id, SessionId):
            raise InvalidValue("A session needs a SessionId.")
        if not isinstance(self.user, User):
            raise InvalidValue("A session needs a User.")

    @classmethod
    def start(cls, session_id: str, username: str, email: Optional[str] = None, name: Optional[str] = None) -> "Session":
        """A new session from the plain values of the request that starts it (a blank email or name counts as none)."""
        return cls(SessionId(session_id), User.of(username, email), SessionName.of(name))

    @property
    def waiting_run(self) -> Optional[PausedRun]:
        """The run that stopped to ask the user, or None."""
        return self.pause.run if self.pause is not None else None

    def messages(self) -> List[Message]:
        """What the session remembers as the messages the steps read (a new list each time)."""
        return self.history.messages()

    def remember(self, message: str, reply: str, limit: HistoryLimit, response: Optional[Response] = None) -> None:
        self.history.remember(message, reply, limit, response)

    def wait_for(self, pause: Pause) -> None:
        """The session now waits for the answer to this question (any earlier one is replaced)."""
        self.pause = pause

    def stop_waiting(self) -> None:
        self.pause = None
