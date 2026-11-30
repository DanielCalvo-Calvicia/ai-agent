import math
from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue

DEFAULT_CHARS_PER_SECOND = 14.0      # how fast the robot talks, to size a gesture to its speech


# Used by: `AgentSettings`, `speech_rate`, `RuntimeSettings`; the tests also use it.
# Path: engine/application/services/settings/agent_settings.py, engine/domain/base_objects/settings/value_objects/speech_rate.py,
# session_runtime/application/runtime/settings/runtime_settings.py
# Used for: How fast the robot talks, in characters per second: a finite number above zero.
@dataclass(frozen=True)
class SpeechRate:
    """How fast the robot talks, in characters per second: a finite number above zero.

    The variable that can change it (AI_AGENT_SPEECH_CHARS_PER_SECOND) is read by the application; the domain holds the default.
    """
    chars_per_second: float = DEFAULT_CHARS_PER_SECOND

    def __post_init__(self) -> None:
        rate = self.chars_per_second
        if isinstance(
            rate,
            bool,
        ) or not isinstance(
            rate,
            (int, float),
        ) or not math.isfinite(rate) or rate <= 0:
            raise InvalidValue(f"The speech rate must be a finite number above zero, not {rate!r}.")


    def seconds_for(self, reply: str) -> float:
        """How long the robot takes to say `reply`, from its length (blanks at the ends do not count)."""
        return len(reply.strip()) / self.chars_per_second


DEFAULT_SPEECH_RATE = SpeechRate()
