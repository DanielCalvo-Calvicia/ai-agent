from dataclasses import dataclass, field
from typing import List

from domain.base_objects.flow.entities.flow_state import FlowState
from domain.base_objects.flow.value_objects.pause_kind import PauseKind


@dataclass
class PausedRun:
    """Everything needed to continue where a flow stopped to ask the user, without planning again: the state, the step that left the flow waiting,
    what was asked and the flow that asked (the next message resumes that one). It holds the user's words: never logged."""
    state: FlowState
    step_index: int                                      # the step that left the flow waiting
    kind: PauseKind                                      # information or a yes/no
    question: str                                        # what the user was told
    requested_items: List[str] = field(default_factory=list)
    flow: str = ""                                       # the flow that stopped
