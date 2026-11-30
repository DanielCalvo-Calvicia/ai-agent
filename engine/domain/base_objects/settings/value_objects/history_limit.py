from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue

DEFAULT_HISTORY_TURNS = 6        # the default of AI_AGENT_HISTORY_TURNS, which the application reads


# Used by: `AgentSettings`, `RuntimeSettings`, `History`, `Session`; the tests also use it.
# Path: engine/application/services/settings/agent_settings.py, session_runtime/application/runtime/settings/runtime_settings.py,
# session_runtime/domain/base_objects/session_objects/session/entities/history.py, session_runtime/domain/base_objects/session_objects/session/session.py
# Used for: How many REQUESTS a session remembers (not messages: a request with no reply is still one).
@dataclass(frozen=True)
class HistoryLimit:
    """How many REQUESTS a session remembers (not messages: a request with no reply is still one). Zero remembers nothing.

    The number is the value of `AI_AGENT_HISTORY_TURNS` (or of `settings.history_turns` of a profile); reading it is the application's.
    """
    turns: int = DEFAULT_HISTORY_TURNS

    def __post_init__(self) -> None:
        if isinstance(self.turns, bool) or not isinstance(self.turns, int) or self.turns < 0:
            raise InvalidValue(f"The history limit must be a whole number, zero or more, not {self.turns!r}.")
