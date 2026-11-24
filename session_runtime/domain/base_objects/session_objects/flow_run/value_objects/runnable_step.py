from dataclasses import dataclass
from typing import Callable, Optional

from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.flow.value_objects.pause_condition_name import PauseConditionName


# Used by: `BuiltFlow`, `StepAttempts`, `StepBuilder`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/flow_run/value_objects/built_flow.py, session_runtime/application/runtime/flow/step_attempts.py, session_runtime/application/selector/step_builder.py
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

    def should_pause(self, state: FlowState) -> bool:
        """Whether the flow must stop after this step and ask the user."""
        return self.pause_if is not None and self.pause_if.holds(state)
