from typing import Any, Dict, Sequence, Tuple

from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.step.value_objects.step_read import StepRead


# Used by: `StepBuilder`; the tests also use it.
# Path: session_runtime/application/selector/step_builder.py
# Used for: What a step is told when its declaration lists the fields it reads and names no `input` function: each field of the state, under the key the
# declaration gives it (`"field"`, `"field?"` or `{"key": "field"}`).
class PlainInput:
    """What a step is told when its declaration lists the fields it reads and names no `input` function: each field of the state, under the key the declaration
    gives it (`"field"`, `"field?"` or `{"key": "field"}`). The text a model reads is written by `ModelInputText`."""

    _reads: Tuple[str, ...]

    def __init__(self, reads: Sequence[StepRead]) -> None:
        self._reads = tuple(reads)

    def __call__(self, state: FlowState) -> Dict[str, Any]:
        return {read.key: getattr(state, read.field.value) for read in self._reads}
