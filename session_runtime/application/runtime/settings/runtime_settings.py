from typing import Optional

from engine.domain.base_objects.settings.value_objects.history_limit import HistoryLimit
from engine.domain.base_objects.settings.value_objects.speech_rate import SpeechRate
from session_runtime.application.ports.outbound.settings_port import SettingsPort


# Used by: `EngineLink`, `engine_link_of()`, `new_dashboard_reader()`, `new_profile_runner()`, `new_session_service()`, `DashboardService`, `StepAttempts`,
# `RetryWait`, `RetryingCaller`, `MessageService` and 8 more; the tests also use it.
# Path: composition_root/containers/session_runtime/engine_link_container.py, composition_root/dependencies/session_runtime/dashboard_dependencies.py,
# composition_root/dependencies/session_runtime/profile_dependencies.py, composition_root/dependencies/session_runtime/session_dependencies.py,
# session_runtime/application/runtime/dashboard/dashboard_service.py, session_runtime/application/runtime/flow/step_attempts.py,
# session_runtime/application/runtime/model/retry_wait.py, session_runtime/application/runtime/model/retrying_caller.py and 9 more files
# Used for: Every setting the runtime reads, through its settings port: how many requests a session remembers (`history_limit`), the tries and the wait between
# them (`max_attempts`, `retry_wait_seconds`), the speech of the robot for its ...
class RuntimeSettings:
    """Every setting the runtime reads, through its settings port: how many requests a session remembers (`history_limit`), the tries and the wait between them (`max_attempts`,
    `retry_wait_seconds`), the speech of the robot for its gestures (`speech_rate`, `gesture_seed`) and the tool actions of a message (`max_mcp_calls`, `parallel_actions`).
    Every value is read on every call, so a change while the service runs is seen. The number a profile sets for itself (history turns, tool calls) wins over the setting. It
    gives the answers the engine's `AgentSettings` gave to the runtime, from the values the engine reads."""

    _port: SettingsPort

    def __init__(self, port: SettingsPort) -> None:
        self._port = port

    def history_limit(self, profile_turns: Optional[int] = None) -> HistoryLimit:
        if profile_turns is not None:
            return HistoryLimit(profile_turns)
        return HistoryLimit(self._port.values().history_turns)

    def max_attempts(self) -> int:
        """How many times something is tried in total (the first try included): one or more."""
        return self._port.values().max_attempts

    def retry_wait_seconds(self) -> float:
        """The base wait in seconds, zero or more."""
        return self._port.values().retry_wait_seconds

    def speech_rate(self) -> SpeechRate:
        return SpeechRate(self._port.values().speech_chars_per_second)

    def gesture_seed(self) -> Optional[int]:
        """The seed of the random gestures, or None (free)."""
        return self._port.values().gesture_seed

    def max_mcp_calls(self, profile_limit: Optional[int] = None) -> int:
        """How many MCP tool actions one message may run; 0 means no limit. The number a profile sets for itself wins."""
        if profile_limit is not None:
            return profile_limit
        return self._port.values().max_mcp_calls

    def parallel_actions(self) -> int:
        """How many independent actions may run at the same time (1 = one after another)."""
        return self._port.values().parallel_actions
