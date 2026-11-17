from dataclasses import dataclass, field
from typing import List, Optional

from domain.base_objects.llm.request.message import Message
from domain.base_objects.llm.response.response import Response
from domain.base_objects.session.helpers.history_messages import messages_of
from domain.base_objects.session.value_objects.history_entry import HistoryEntry
from domain.base_objects.session.value_objects.history_limit import HistoryLimit


@dataclass
class History:
    """What a session remembers: one HistoryEntry per request, oldest first. It keeps only the last `limit` requests.

    Holds the user's words: never logged.
    """
    entries: List[HistoryEntry] = field(default_factory=list)

    def remember(self, message: str, reply: str, limit: HistoryLimit, response: Optional[Response] = None) -> None:
        """Adds one request and forgets the oldest ones beyond the `limit` (zero keeps nothing)."""
        self.entries.append(HistoryEntry(message, reply, response))
        if len(self.entries) > limit.turns:
            del self.entries[:len(self.entries) - limit.turns]

    def messages(self) -> List[Message]:
        """The entries as messages for the steps: a NEW list each time, so a step cannot change what the session remembers."""
        return messages_of(self.entries)
