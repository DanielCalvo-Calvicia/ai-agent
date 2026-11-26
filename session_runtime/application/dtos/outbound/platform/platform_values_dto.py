from dataclasses import dataclass
from typing import Optional


# Used by: `platform_values_of()`, `SettingsPort`, `SettingsLinkAdapter`.
# Path: session_runtime/application/mappers/outbound/platform/platform_values_mapper.py, session_runtime/application/ports/outbound/settings_port.py,
# session_runtime/infrastructure/outbound/engine_link/settings_adapter.py
# Used for: The settings the runtime reads, as the runtime holds them: how many requests a session remembers, the tries and the wait between them, how fast the
# robot talks, the seed of the gestures, the tool actions of a message and how many ...
@dataclass(frozen=True)
class PlatformValuesDTO:
    """The settings the runtime reads, as the runtime holds them: how many requests a session remembers, the tries and the wait between them, how fast the robot talks, the
    seed of the gestures, the tool actions of a message and how many actions run together. The engine reads and checks them; the names of the variables do not change."""
    history_turns: int
    max_attempts: int
    retry_wait_seconds: float
    speech_chars_per_second: float
    gesture_seed: Optional[int]
    max_mcp_calls: int
    parallel_actions: int
