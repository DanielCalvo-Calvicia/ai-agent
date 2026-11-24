from dataclasses import dataclass
from typing import List, Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm.request.message import Message
from engine.domain.base_objects.llm.request.message.value_objects.role import Role
from session_runtime.domain.base_objects.default_response.response import Response


# Used by: `History`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/session/entities/history.py
# Used for: What a session remembers of ONE request: the words of the user, the reply that was sent and, when the run had one, the structured Response.
@dataclass(frozen=True)
class HistoryEntry:
    """What a session remembers of ONE request: the words of the user, the reply that was sent and, when the run had one, the structured Response.

    `reply` may be empty (a movement that went ahead in silence); `response` is None for an exchange remembered as text only. The steps read the entries
    as messages (`helpers/history_messages.py`). It holds the user's words: no log line, metric or span ever holds a HistoryEntry.
    """
    message: str
    reply: str
    response: Optional[Response] = None

    def __post_init__(self) -> None:
        if not isinstance(self.message, str) or not self.message.strip():
            raise InvalidValue("The message of a history entry cannot be empty.")
        if not isinstance(self.reply, str):
            raise InvalidValue("The reply of a history entry must be a text (empty when nothing was said).")
        if self.response is not None and not isinstance(self.response, Response):
            raise InvalidValue("The response of a history entry must be a Response or nothing.")

    def messages(self) -> List[Message]:
        """This request as the steps read it: the message of the user, then the reply when there is one (a blank reply is not a message)."""
        messages = [Message.of(Role.USER, self.message)]
        if self.reply.strip():
            messages.append(Message.of(Role.ASSISTANT, self.reply))
        return messages
