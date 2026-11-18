import math
from dataclasses import dataclass

from domain.base_objects._shared.errors.invalid_value import InvalidValue

DEFAULT_CHARS_PER_SECOND = 14.0      # how fast the robot talks, to size a gesture to its speech


@dataclass(frozen=True)
class SpeechRate:
    """How fast the robot talks, in characters per second: a finite number above zero.

    The variable that can change it (AI_AGENT_SPEECH_CHARS_PER_SECOND) is read by the application; the domain holds the default.
    """
    chars_per_second: float = DEFAULT_CHARS_PER_SECOND

    def __post_init__(self) -> None:
        value = self.chars_per_second
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            raise InvalidValue(f"The speech rate must be a finite number above zero, not {value!r}.")


    def seconds_for(self, reply: str) -> float:
        """How long the robot takes to say `reply`, from its length (blanks at the ends do not count)."""
        return len(reply.strip()) / self.chars_per_second


DEFAULT_SPEECH_RATE = SpeechRate()
