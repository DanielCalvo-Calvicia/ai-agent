from typing import Optional

from shared_logging import get_logger

from engine.application.ports.outbound.settings_port import SettingsPort
from engine.domain.base_objects.settings.value_objects.speech_rate import DEFAULT_CHARS_PER_SECOND, SpeechRate
from engine.domain.base_objects.settings.value_objects.history_limit import DEFAULT_HISTORY_TURNS, HistoryLimit

logger = get_logger(__name__)

# ---- how many requests a session remembers
HISTORY_VARIABLE = "AI_AGENT_HISTORY_TURNS"

# ---- every "try again" of the agent (LLM calls, MCP tool calls, a step that says `retry`) and the wait before the next try
DEFAULT_MAX_ATTEMPTS = 3
MAX_ATTEMPTS_VARIABLE = "AI_AGENT_MAX_ATTEMPTS"
# Seconds to wait before the second try of an LLM call that failed for lack of capacity; it doubles on every try (up to 8 times this value). 0 = no wait.
DEFAULT_RETRY_WAIT_SECONDS = 1.0
RETRY_WAIT_VARIABLE = "AI_AGENT_RETRY_WAIT_SECONDS"

# ---- the arm gesture that goes with a spoken reply
CHARS_PER_SECOND_VARIABLE = "AI_AGENT_SPEECH_CHARS_PER_SECOND"      # how fast the robot talks, to size the gesture
SEED_VARIABLE = "AI_AGENT_EXPRESSION_SEED"                          # a number makes the gestures repeatable (tests)

# ---- tool actions
DEFAULT_MAX_MCP_CALLS = 5
MAX_MCP_CALLS_VARIABLE = "AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE"
PARALLEL_VARIABLE = "AI_AGENT_PARALLEL_ACTIONS"

# ---- the configuration watcher (off unless asked for)
WATCH_CONFIG_VARIABLE = "AI_AGENT_WATCH_CONFIG"

# ---- the internal routes: each group is off unless its own variable is `1` (ADR-023, T-13.2); no deployed environment sets them
INTERNAL_ADMIN_VARIABLE = "AI_AGENT_INTERNAL_ADMIN"
INTERNAL_DOCS_VARIABLE = "AI_AGENT_INTERNAL_DOCS"
INTERNAL_DASHBOARD_VARIABLE = "AI_AGENT_INTERNAL_DASHBOARD"
INTERNAL_TRACES_VARIABLE = "AI_AGENT_INTERNAL_TRACES"
DEFAULT_TRACE_MAX_MESSAGES = 50
TRACE_MAX_MESSAGES_VARIABLE = "AI_AGENT_TRACE_MAX_MESSAGES"
DEFAULT_TRACE_MAX_BYTES = 2_000_000
TRACE_MAX_BYTES_VARIABLE = "AI_AGENT_TRACE_MAX_BYTES"
ENVIRONMENT_VARIABLE = "APP_ENV"


# Used by: `config_watcher()`, `create_app()`, `trace_container()`, `new_config_watcher()`, `new_trace_store()`, `InternalSwitches`, `PlatformService`; the
# tests also use it.
# Path: composition_root/containers/engine/configuration_container.py, composition_root/containers/service_container.py,
# composition_root/containers/session_runtime/trace_container.py, composition_root/dependencies/engine/watcher_dependencies.py,
# composition_root/dependencies/session_runtime/trace_dependencies.py, composition_root/startup/internal_switches.py,
# engine/application/services/platform/platform_service.py
# Used for: Every setting the agent reads from the variables, in one place, through the settings port: how many requests a session remembers (`history_limit`),
# the tries and the wait between them (`max_attempts`, `retry_wait_seconds`), the ...
class AgentSettings:
    """Every setting the agent reads from the variables, in one place, through the settings port: how many requests a session remembers (`history_limit`), the tries and
    the wait between them (`max_attempts`, `retry_wait_seconds`), the speech of the robot for its gestures (`speech_rate`, `gesture_seed`) and the tool actions of a
    message (`max_mcp_calls`, `parallel_actions`). Every value is read on every call, so a change while the service runs is seen. It was four classes,
    `HistorySettings`, `RetrySettings`, `SpeechSettings` and `ToolSettings`, until T-11.3."""

    _settings: SettingsPort

    def __init__(self, settings: SettingsPort) -> None:
        self._settings = settings

    # -------------------------------------------------------------------------------------------------- history

    def history_limit(self, profile_turns: Optional[int] = None) -> HistoryLimit:
        if profile_turns is not None:
            return HistoryLimit(profile_turns)
        raw = (self._settings.get(HISTORY_VARIABLE) or "").strip()
        if not raw:
            return HistoryLimit(DEFAULT_HISTORY_TURNS)
        try:
            return HistoryLimit(int(raw))
        except ValueError:                      # not a number, or a number the domain refuses (negative)
            return HistoryLimit(DEFAULT_HISTORY_TURNS)

    # -------------------------------------------------------------------------------------------------- tries and waits

    def max_attempts(self) -> int:
        """How many times something is tried in total (the first try included): one or more."""
        try:
            return max(
                1,
                int(self._settings.get(MAX_ATTEMPTS_VARIABLE) or DEFAULT_MAX_ATTEMPTS),
            )
        except ValueError:
            return DEFAULT_MAX_ATTEMPTS

    def retry_wait_seconds(self) -> float:
        """The base wait in seconds, zero or more."""
        raw = self._settings.get(RETRY_WAIT_VARIABLE)
        if raw is None:
            return DEFAULT_RETRY_WAIT_SECONDS
        try:
            return max(
                0.0,
                float(raw),
            )
        except ValueError:
            return DEFAULT_RETRY_WAIT_SECONDS

    # -------------------------------------------------------------------------------------------------- speech and gestures

    def speech_rate(self) -> SpeechRate:
        """How fast the robot talks; a value that is not a number above zero is the default."""
        try:
            characters_per_second = float((self._settings.get(CHARS_PER_SECOND_VARIABLE) or "").strip() or DEFAULT_CHARS_PER_SECOND)
        except ValueError:
            return SpeechRate()
        is_a_usable_number = characters_per_second > 0 and characters_per_second == characters_per_second and characters_per_second != float("inf")
        if is_a_usable_number:
            return SpeechRate(characters_per_second)
        return SpeechRate()

    def gesture_seed(self) -> Optional[int]:
        """The seed of the random gestures, or None (free) when the variable is empty or not a whole number."""
        raw = (self._settings.get(SEED_VARIABLE) or "").strip()
        if not raw:
            return None
        try:
            return int(raw)
        except ValueError:
            return None

    # -------------------------------------------------------------------------------------------------- tool actions

    def max_mcp_calls(self, profile_limit: Optional[int] = None) -> int:
        """How many MCP tool actions one message may run; 0 means no limit. The number a profile sets for itself wins over the variable (Q13-7). A value of
        the variable that is not a whole number, or is negative, falls back to the default with a warning (never to 0: a typing mistake must not remove
        the limit)."""
        if profile_limit is not None:
            return profile_limit
        raw = (self._settings.get(MAX_MCP_CALLS_VARIABLE) or "").strip()
        if not raw:
            return DEFAULT_MAX_MCP_CALLS
        try:
            call_limit = int(raw)
        except ValueError:
            call_limit = -1
        if call_limit < 0:
            logger.warning(
                "Invalid MCP call limit, using the default",
                variable=MAX_MCP_CALLS_VARIABLE,
                default=DEFAULT_MAX_MCP_CALLS,
            )
            return DEFAULT_MAX_MCP_CALLS
        return call_limit

    def watch_config(self) -> bool:
        """Whether the files of the configuration are watched and reloaded when they change (`AI_AGENT_WATCH_CONFIG=1`; off when unset)."""
        return (self._settings.get(WATCH_CONFIG_VARIABLE) or "").strip() == "1"

    # -------------------------------------------------------------------------------------------------- the internal routes

    def internal_switch(self, variable: str) -> bool:
        """Whether an internal group is on: only the value `1` turns it on; unset, empty or anything else is off."""
        return (self._settings.get(variable) or "").strip() == "1"

    def trace_max_messages(self) -> int:
        """How many messages the trace store keeps (the oldest is dropped); one or more; a value that is not a number is the default."""
        return self._positive_number(
            TRACE_MAX_MESSAGES_VARIABLE,
            DEFAULT_TRACE_MAX_MESSAGES,
        )

    def trace_max_bytes(self) -> int:
        """How many bytes one message of the trace store may hold; one or more; a value that is not a number is the default."""
        return self._positive_number(
            TRACE_MAX_BYTES_VARIABLE,
            DEFAULT_TRACE_MAX_BYTES,
        )

    def environment(self) -> str:
        """The environment the service runs in (`APP_ENV`, the one `shared_logging` reads), lower case; empty when unset."""
        return (self._settings.get(ENVIRONMENT_VARIABLE) or "").strip().lower()

    def _positive_number(self, variable: str, default: int) -> int:
        raw = (self._settings.get(variable) or "").strip()
        if not raw:
            return default
        try:
            number = int(raw)
        except ValueError:
            return default
        if number < 1:
            return default
        return number

    def parallel_actions(self) -> int:
        """How many independent actions may run at the same time (1 = one after another)."""
        try:
            return max(
                1,
                int(self._settings.get(PARALLEL_VARIABLE) or "1"),
            )
        except ValueError:
            return 1
