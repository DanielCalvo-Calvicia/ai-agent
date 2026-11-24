from dataclasses import dataclass, field
from typing import List, Optional

from engine.domain.base_objects.llm.request.message import Message
from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.domain.base_objects.session_objects.session.value_objects.history_entry import HistoryEntry
from engine.domain.base_objects.settings.value_objects.history_limit import HistoryLimit


# Used by: `Session`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/session/session.py
# Used for: What a session remembers: one HistoryEntry per request, oldest first.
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
        all_messages: List[Message] = []
        for entry in self.entries:
            all_messages.extend(entry.messages())
        return all_messages
