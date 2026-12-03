from contextlib import contextmanager
from contextvars import ContextVar
from typing import Iterator, Optional

from engine.domain.base_objects.mcp.value_objects.tool_call_record import ToolCallRecord
from session_runtime.application.runtime.tools.wait_budget_holder import WaitBudgetHolder
from engine.domain.base_objects.mcp.entities.tool_failures import ToolFailures


# Used by: `create_app()`, `profile_runner()`, `session_service()`, `new_profile_runner()`, `ProfileRuns`, `ActionExecutor`, `CodeStepContext`, `McpAction`,
# `OperatorAttempts`, `ToolCaller` and 3 more; the tests also use it.
# Path: composition_root/containers/service_container.py, composition_root/containers/session_runtime/services_container.py,
# composition_root/dependencies/session_runtime/profile_dependencies.py, scripts/run_profile.py,
# session_runtime/application/runtime/steps/code/action_executor.py, session_runtime/application/runtime/steps/code/code_step_context.py,
# session_runtime/application/runtime/steps/code/mcp_action.py, session_runtime/application/runtime/steps/code/operator_attempts.py and 4 more files
# Used for: What the MCP adapter tells the step that is running, kept in two context variables (D8).
class ContextToolActivity:
    """What the MCP adapter tells the step that is running, kept in two context variables (D8). A step wraps one attempt in `watch_attempt()` and the run of
    a message in `wait_budget(seconds)`; the adapter reports into them from the same context. A thread the executor starts must be started with
    `contextvars.copy_context().run`: it then shares the same objects. Nothing happens when nobody is watching. It carries no argument and no answer of a tool.

    The old module-level functions of `ports/outbound/tool_failures.py` and `tool_wait_budget.py` are this object's methods; one is built by the composition
    root and given to both the adapter and the steps."""

    _failures: ContextVar[Optional[ToolFailures]]
    _budget: ContextVar[Optional[WaitBudgetHolder]]

    def __init__(self) -> None:
        self._failures = ContextVar("mcp_tool_failures", default=None)
        self._budget = ContextVar("mcp_tool_wait_budget", default=None)

    # -- what the steps use ---------------------------------------------------------------------------------------------

    @contextmanager
    def watch_attempt(self) -> Iterator[ToolFailures]:
        """The step loop wraps one attempt in this; the adapter reports into it."""
        failures = ToolFailures()
        token = self._failures.set(failures)
        try:
            yield failures
        finally:
            self._failures.reset(token)

    @contextmanager
    def wait_budget(self, seconds: float) -> Iterator[WaitBudgetHolder]:
        """The action loop wraps the run of one message in this; the adapter spends from it and never waits past it."""
        holder = WaitBudgetHolder(seconds)
        token = self._budget.set(holder)
        try:
            yield holder
        finally:
            self._budget.reset(token)

    # -- what the engine's MCP adapter calls (the engine's `ToolActivityPort`, given to it as an argument by the composition root) -----------------------------------------------------------------------------

    def report_call(self, call: ToolCallRecord) -> None:
        failures = self._failures.get()
        if failures is not None:
            failures.add_call(call)

    def report_final_failure(self) -> None:
        failures = self._failures.get()
        if failures is not None:
            failures.report_final()

    def last_call(self) -> Optional[ToolCallRecord]:
        """The last tool call the adapter reported into the running attempt (its outcome and tries, never its arguments or answer), or None; the trace reads it right after a call."""
        failures = self._failures.get()
        if failures is None or not failures.calls:
            return None
        return failures.calls[-1]

    def remaining_wait_seconds(self) -> Optional[float]:
        holder = self._budget.get()
        return None if holder is None else holder.remaining()

    def spend_wait_seconds(self, seconds: float) -> None:
        holder = self._budget.get()
        if holder is not None:
            holder.spend(seconds)
