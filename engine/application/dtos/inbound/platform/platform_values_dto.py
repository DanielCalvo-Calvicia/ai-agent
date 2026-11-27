from dataclasses import dataclass
from typing import Optional


# Used by: `PlatformPort`, `PlatformService`, `PlatformAdapter`, `platform_values_of()`.
# Path: engine/application/ports/inbound/platform_port.py, engine/application/services/platform/platform_service.py,
# engine/infrastructure/inbound/session_runtime_link/routes/platform_adapter.py, session_runtime/application/mappers/outbound/platform/platform_values_mapper.py
# Used for: The settings the runtime reads, already read and checked by the engine (a value that was missing or wrong is the default): how many requests a
# session remembers, the tries and the wait between them, how fast the robot talks, the ...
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
