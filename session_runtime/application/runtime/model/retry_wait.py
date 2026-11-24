from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.services.settings.agent_settings import AgentSettings
from session_runtime.domain.operations.failure.retry_rules import seconds_to_wait


# Used by: `FlowBuilder`, `RetryingCaller`; the tests also use it.
# Path: session_runtime/application/selector/flow_builder.py, session_runtime/application/runtime/model/retrying_caller.py
# Used for: Waits before the next try of an LLM call.
class RetryWait:
    """Waits before the next try of an LLM call. Only a lack of capacity is waited for, the wait doubles on every try up to eight times the base
    (`operations/failure`), and a base of 0 means no wait. The sleep goes through the clock port, so a test takes no real time."""

    _settings: AgentSettings
    _clock: ClockPort

    def __init__(self, settings: AgentSettings, clock: ClockPort) -> None:
        self._settings = settings
        self._clock = clock

    def wait(self, attempt: int, error: BaseException) -> float:
        """Waits and returns the seconds waited (0 when there was nothing to wait for)."""
        seconds = seconds_to_wait(
            attempt,
            error,
            self._settings.retry_wait_seconds(),
        )
        if seconds > 0:
            self._clock.sleep(seconds)
        return seconds
