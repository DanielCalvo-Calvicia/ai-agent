from abc import ABC, abstractmethod
from typing import Any, Mapping, Sequence


# Used by: `DashboardContainer`, `session_service()`, `new_session_service()`, `MessageService`, `SessionService`, `MemoryActivity`.
# Path: composition_root/containers/session_runtime/dashboard_container.py, composition_root/containers/session_runtime/services_container.py,
# composition_root/dependencies/session_runtime/session_dependencies.py, session_runtime/application/runtime/session/message_service.py,
# session_runtime/application/runtime/session/session_service.py, session_runtime/infrastructure/outbound/dashboard/memory_activity.py
# Used for: What the runtime tells whoever counts what the service has been doing, for the dashboard (ADR-023): a session began or ended and a message finished,
# with the calls it made.
class ActivityPort(ABC):
    """What the runtime tells whoever counts what the service has been doing, for the dashboard (ADR-023): a session began or ended and a message finished, with the calls it made.
    Only built when the dashboard switch is on; recording never raises into a message. The calls are plain data: the step, the model, the tokens and the cost, never a word of the
    user or a tool argument."""

    @abstractmethod
    def session_started(self, session_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def session_ended(self, session_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def message_finished(self, session_id: str, profile: str, flow: str, calls: Sequence[Mapping[str, Any]], failed: bool) -> None:
        """A message ended (answered or failed) after those model calls (`step`, `model`, `prompt_tokens`, `completion_tokens`, `total_tokens`, `cost_usd` or None)."""
        raise NotImplementedError
