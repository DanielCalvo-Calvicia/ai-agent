from dataclasses import dataclass
from typing import List, Tuple

from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.runnable_step import RunnableStep
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_result import FlowResult
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.flow.flow import Flow
from session_runtime.domain.base_objects.session_objects.flow_run.helpers.new_state import new_state
from session_runtime.domain.base_objects.session_objects.flow_run.helpers.result_builders import result_builder
from engine.domain.base_objects.llm.request.message.message import Message


# Used by: `FlowRunner`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/flow/flow_runner.py, session_runtime/application/selector/flow_builder.py
# Used for: A flow declaration with the steps it runs, ready: the `RunnableStep` of each place, in order.
@dataclass(frozen=True)
class BuiltFlow:
    """A flow declaration with the steps it runs, ready: the `RunnableStep` of each place, in order. The state a new message starts with and the result of the flow
    follow from the declaration (`new_state` and `result_builder` of the domain)."""
    flow: Flow
    steps: Tuple[RunnableStep, ...]

    @property
    def name(self) -> str:
        return self.flow.name.value

    def new_state(self, message: str, history: List[Message]) -> FlowState:
        """The state a new message starts with: the user message and the earlier turns, of the class the steps of the flow need."""
        return new_state(self.flow.step_names, message, history)

    def build_result(self, state: FlowState) -> FlowResult:
        """The result of the flow from the state it ended with: the builder of the step the result comes from."""
        return result_builder(self.flow.result_from.value)(state)
