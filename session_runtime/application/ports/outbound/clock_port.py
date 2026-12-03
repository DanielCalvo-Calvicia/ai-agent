from abc import ABC, abstractmethod
from datetime import datetime


# Used by: `new_activity()`, `new_dashboard_reader()`, `new_profile_runner()`, `new_session_service()`, `new_trace_store()`, `DashboardService`,
# `SystemPromptBuilder`, `ModelCaller`, `RetryWait`, `MessageService` and 7 more; the tests also use it.
# Path: composition_root/dependencies/session_runtime/dashboard_dependencies.py, composition_root/dependencies/session_runtime/profile_dependencies.py,
# composition_root/dependencies/session_runtime/session_dependencies.py, composition_root/dependencies/session_runtime/trace_dependencies.py,
# session_runtime/application/runtime/dashboard/dashboard_service.py, session_runtime/application/runtime/llm/system_prompt_builder.py,
# session_runtime/application/runtime/model/model_caller.py, session_runtime/application/runtime/model/retry_wait.py and 8 more files
# Used for: Time, and the wait, as the runtime needs them.
class ClockPort(ABC):
    """Time, and the wait, as the runtime needs them. The runtime never reads the system clock or sleeps itself, so a test can run a retry with no real time."""

    @abstractmethod
    def now(self) -> datetime:
        """The current date and time, with its time zone."""
        raise NotImplementedError

    @abstractmethod
    def monotonic(self) -> float:
        """Seconds from a clock that never goes back: for measuring how long something took."""
        raise NotImplementedError

    @abstractmethod
    def time_ns(self) -> int:
        """Nanoseconds since the epoch: for the start and the end of a call in the usage report."""
        raise NotImplementedError

    @abstractmethod
    def sleep(self, seconds: float) -> None:
        """Waits."""
        raise NotImplementedError

    @abstractmethod
    def now_text(self) -> str:
        """The current date and time as the system prompt says it, for example `Monday, 2026-09-21, 14:03 (UTC+02:00)`."""
        raise NotImplementedError
