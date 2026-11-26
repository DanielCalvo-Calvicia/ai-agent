import threading

from engine.domain.base_objects.mcp.value_objects.tool_wait_budget import ToolWaitBudget


# Used by: `ContextToolActivity`.
# Path: session_runtime/application/runtime/tools/context_tool_activity.py
# Used for: The budget of one message, shared by the threads that call tools: the domain budget is immutable, so a lock guards the one that is current.
class WaitBudgetHolder:
    """The budget of one message, shared by the threads that call tools: the domain budget is immutable, so a lock guards the one that is current."""

    _budget: ToolWaitBudget
    _lock: threading.Lock

    def __init__(self, seconds: float) -> None:
        self._budget = ToolWaitBudget(seconds)
        self._lock = threading.Lock()

    def remaining(self) -> float:
        with self._lock:
            return self._budget.remaining()

    def spend(self, seconds: float) -> None:
        with self._lock:
            self._budget = self._budget.after_spending(seconds)
