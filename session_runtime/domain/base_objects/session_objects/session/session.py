from dataclasses import dataclass, field
from typing import List, Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from engine.domain.base_objects.llm.request.message import Message
from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.domain.base_objects.session_objects.session.entities.history import History
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause import Pause
from engine.domain.base_objects.settings.value_objects.history_limit import HistoryLimit
from engine.domain.base_objects.profile.value_objects.profile_name import ProfileName
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_id import PauseId
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_refusal import PauseRefusal
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_resolution import PauseResolution
from session_runtime.domain.base_objects.session_objects.session.value_objects.session_id import SessionId
from session_runtime.domain.base_objects.session_objects.session.value_objects.session_name import SessionName
from session_runtime.domain.base_objects.session_objects.user.user import User


# Used by: `resolve_waiting_question()`, `MessageService`, `SessionRegistry`, `SessionService`; the tests also use it.
# Path: session_runtime/application/runtime/flow/helpers/resolve_waiting_question.py, session_runtime/application/runtime/session/message_service.py,
# session_runtime/application/runtime/session/session_registry.py, session_runtime/application/runtime/session/session_service.py
# Used for: One started session: who it belongs to, the last requests it remembers and, when a run stopped to ask the user something, the question it waits for.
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
        return cls(
            SessionId(session_id),
            User.of(username, email),
            SessionName.of(name),
        )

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

    def resolve_pause(self, request_pause_id: Optional[PauseId], profile: ProfileName, profile_named: bool) -> PauseResolution:
        """What a message does to the question this session is waiting an answer to (the rule of the old `SessionService._question`).

        `request_pause_id` is the id the message carries, `profile` the profile it will run and `profile_named` whether the request named one (a request that
        names none and carries no id is a LEGACY one). The cases:

        - an id and nothing waiting, or an id that is not the waiting one -> refused, `pause_not_found`;
        - the right id and another profile -> refused, `profile_mismatch` (the run stays paused and keeps its id);
        - the right id and the same profile -> resume;
        - no id, nothing waiting -> nothing;
        - no id, a profile named -> the waiting question is discarded;
        - no id, no profile named -> resume (legacy: the message answers the question as before).
        """
        waiting = self.pause
        if request_pause_id is not None:
            if waiting is None or request_pause_id != waiting.pause_id:
                return PauseResolution(refusal=PauseRefusal.PAUSE_NOT_FOUND)
            if profile != waiting.profile:
                return PauseResolution(refusal=PauseRefusal.PROFILE_MISMATCH)
            return PauseResolution(run=waiting.run)
        if waiting is None:
            return PauseResolution()
        if not profile_named:
            return PauseResolution(run=waiting.run)
        return PauseResolution(discarded=True)
