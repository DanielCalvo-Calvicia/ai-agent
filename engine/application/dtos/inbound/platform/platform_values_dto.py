from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class PlatformValuesDTO:
    """The settings the runtime reads, already read and checked by the engine (a value that was missing or wrong is the default): how many requests a session remembers, the
    tries and the wait between them, how fast the robot talks, the seed of the gestures, the tool actions of a message and how many actions run together. The names of the
    environment variables do not change."""
    history_turns: int
    max_attempts: int
    retry_wait_seconds: float
    speech_chars_per_second: float
    gesture_seed: Optional[int]
    max_mcp_calls: int
    parallel_actions: int
