from dataclasses import dataclass
from typing import Callable, Optional, Tuple

from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.flow.value_objects.pause_condition_name import PauseConditionName


# Used by: `FlowRunner`, `StepAttempts`, `StepBuilder`, `BuiltFlow`; the tests also use it.
# Path: session_runtime/application/runtime/flow/flow_runner.py, session_runtime/application/runtime/flow/step_attempts.py,
# session_runtime/application/selector/step_builder.py, session_runtime/domain/base_objects/session_objects/flow_run/value_objects/built_flow.py
# Used for: One position of a flow, ready to run: what it is called, the function that does its work on the shared state, the condition after which the flow
# stops to ask the user (`pause_if`) and whether a step whose answer says `retry` or ...
@dataclass(frozen=True)
class RunnableStep:
    """One position of a flow, ready to run: what it is called, the function that does its work on the shared state, the condition after which the flow stops to ask
    the user (`pause_if`) and whether a step whose answer says `retry` or `error` runs again (`retry_on_status`). Both rules come from the place the step has in the
    flow file (`StepRef`). It was `Step` of `runtime/step/spec.py`, whose `pause_if` was a function: the domain names the conditions now."""
    name: str
    run: Callable[[FlowState], None]
    pause_if: Optional[PauseConditionName] = None
    retry_on_status: bool = False
    step_id: Optional[int] = None                  # the number it has in failures and metrics (`legacy_id`)
    reads: Tuple[Tuple[str, str], ...] = ()        # (key, state field) of what the step declares it reads: the trace shows their values when it starts
    tool_servers: Tuple[str, ...] = ()             # the servers its scope lets it use: the trace shows the scope that applied
