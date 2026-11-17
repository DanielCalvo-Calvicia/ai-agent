from typing import Iterable, List

from domain.base_objects.llm.request.message import Message
from domain.base_objects.llm.request.message.value_objects.role import Role
from domain.base_objects.session.value_objects.history_entry import HistoryEntry


def messages_of(entries: Iterable[HistoryEntry]) -> List[Message]:
    """The remembered exchanges as the steps read them, oldest first: the message of the user, then the reply when there is one (a blank reply is not a message)."""
    messages: List[Message] = []
    for entry in entries:
        messages.append(Message.of(Role.USER, entry.message))
        if entry.reply.strip():
            messages.append(Message.of(Role.ASSISTANT, entry.reply))
    return messages
