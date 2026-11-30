from typing import Sequence, Tuple

from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState


# Used by: `StepBuilder`; the tests also use it.
# Path: session_runtime/application/selector/step_builder.py
# Used for: What a step does with its answer when its declaration lists the fields it writes and names no `apply` function: each field is copied from the answer
# to the state when it has a value, or always when the declaration says ...
class PlainApply:
    """What a step does with its answer when its declaration lists the fields it writes and names no `apply` function: each field is copied from the answer to
    the state when it has a value, or always when the declaration says `write_always` (the step writes even what its answer leaves out)."""

    _writes: Tuple[str, ...]
    _always: bool

    def __init__(self, writes: Sequence[str], always: bool = False) -> None:
        self._writes = tuple(writes)
        self._always = always

    def __call__(self, state: FlowState, response: Response) -> None:
        for field_name in self._writes:
            field_content = getattr(response, field_name)
            if self._always or field_content:
                setattr(state, field_name, field_content)
