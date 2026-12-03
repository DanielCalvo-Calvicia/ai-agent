from abc import ABC, abstractmethod
from typing import Any, Mapping


# Used by: `new_dashboard_reader()`, `DashboardService`, `MemoryActivity`.
# Path: composition_root/dependencies/session_runtime/dashboard_dependencies.py, session_runtime/application/runtime/dashboard/dashboard_service.py,
# session_runtime/infrastructure/outbound/dashboard/memory_activity.py
# Used for: What the dashboard reads of what the service has been doing: the counters of each session that is open and the usage totals since start.
class ActivityStorePort(ABC):
    """What the dashboard reads of what the service has been doing: the counters of each session that is open and the usage totals since start. Plain data."""

    @abstractmethod
    def sessions(self) -> Mapping[str, Mapping[str, Any]]:
        """By session id: `started_at`, `messages`, `failed_messages`, `profiles`, `prompt_tokens`, `completion_tokens`, `total_tokens`, `cost_usd`."""
        raise NotImplementedError

    @abstractmethod
    def usage(self) -> Mapping[str, Any]:
        """The totals since start: `total`, and `by_profile`, `by_flow`, `by_step` and `by_model`, each with `calls`, the tokens and the cost."""
        raise NotImplementedError
