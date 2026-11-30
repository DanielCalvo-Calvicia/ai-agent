from dataclasses import dataclass
from typing import Dict, Union

from engine.domain.base_objects.llm.request.message.value_objects.content import Content
from engine.domain.base_objects.llm.request.message.value_objects.role import Role


# Used by: `request_of()`, `Request`, `FlowRunner`, `ResumeHandler`, `RequestBuilder`, `SystemPromptBuilder`, `ProfileRunner`, `FlowState`, `new_state()`,
# `BuiltFlow` and 4 more; the tests also use it.
# Path: engine/application/mappers/inbound/model_call/model_call_mappers.py, engine/domain/base_objects/llm/request/request.py,
# session_runtime/application/runtime/flow/flow_runner.py, session_runtime/application/runtime/flow/resume_handler.py,
# session_runtime/application/runtime/llm/request_builder.py, session_runtime/application/runtime/llm/system_prompt_builder.py,
# session_runtime/application/runtime/profile/profile_runner.py, session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py and 6 more
# files
# Used for: One chat message: who says it and what.
@dataclass(frozen=True)
class Message:
    """One chat message: who says it and what. The text is never blank."""
    role: Role
    content: Content

    @classmethod
    def of(cls, role: Union[Role, str], content: str) -> "Message":
        """A message from plain values: the role as a member or its text, the content as text."""
        return cls(
            Role.of(role),
            Content(content),
        )

    def to_dict(self) -> Dict[str, str]:
        return {"role": self.role.value, "content": self.content.value}
