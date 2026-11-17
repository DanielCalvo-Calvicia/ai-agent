from dataclasses import dataclass
from typing import Dict, Union

from domain.base_objects.llm.request.message.value_objects.content import Content
from domain.base_objects.llm.request.message.value_objects.role import Role


@dataclass(frozen=True)
class Message:
    """One chat message: who says it and what. The text is never blank."""
    role: Role
    content: Content

    @classmethod
    def of(cls, role: Union[Role, str], content: str) -> "Message":
        """A message from plain values: the role as a member or its text, the content as text."""
        return cls(Role.of(role), Content(content))

    def to_dict(self) -> Dict[str, str]:
        return {"role": self.role.value, "content": self.content.value}
