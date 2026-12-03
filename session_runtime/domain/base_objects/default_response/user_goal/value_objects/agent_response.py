from dataclasses import dataclass, field

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `UserGoal`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/user_goal/user_goal.py
# Used for: the field `user_goal.agent_response` of the answer schema the models write.
@dataclass(frozen=True)
class AgentResponse:
    """schema: user_goal.agent_response. The text the agent says to the user: the reply. Blank until a step writes it (triage leaves it empty). The user's
    words are in it, so its repr hides it."""
    value: str = field(default="", repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self.value, str):
            raise InvalidValue("The agent response must be a text.")
