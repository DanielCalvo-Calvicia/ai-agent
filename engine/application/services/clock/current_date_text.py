from engine.application.ports.outbound.clock_port import ClockPort


# Used by: `FlowBuilder`, `SystemPromptBuilder`; the tests also use it.
# Path: session_runtime/application/selector/flow_builder.py, session_runtime/application/runtime/llm/system_prompt_builder.py
# Used for: The current date and time as the system prompt says it, for example `Monday, 2026-09-21, 14:03 (UTC+02:00)` (it was `now_text` of
# `support/clock.py`).
class CurrentDateText:
    """The current date and time as the system prompt says it, for example `Monday, 2026-09-21, 14:03 (UTC+02:00)` (it was `now_text` of `support/clock.py`)."""

    _clock: ClockPort

    def __init__(self, clock: ClockPort) -> None:
        self._clock = clock

    def now_text(self) -> str:
        now = self._clock.now()
        offset = now.strftime("%z") or "+0000"
        return f"{now.strftime('%A, %Y-%m-%d, %H:%M')} (UTC{offset[:3]}:{offset[3:]})"
