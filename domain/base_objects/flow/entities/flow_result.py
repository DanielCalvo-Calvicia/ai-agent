from dataclasses import dataclass
from typing import Optional, Tuple

from domain.base_objects.flow.entities.flow_state import FlowState
from domain.base_objects.flow.entities.paused_run import PausedRun
from domain.base_objects.movement.movement import Movement


@dataclass
class FlowResult:
    """What a flow returns for a message: the reply for the user, the run that is still waiting for them (if any) and, for the movement and expression
    flows, the movements to run. The runner that ran the flow sets `flow` and `state`."""
    reply: str
    paused: Optional[PausedRun] = None
    movements: Tuple[Movement, ...] = ()        # the validated movement sequence, in execution order (empty when nothing is to be moved)
    flow: str = ""                              # the flow that produced this result
    state: Optional[FlowState] = None           # the state it ended with
    ended_early: bool = False                   # the user cut the run short (stop or decline): the reply is final, nothing more is to be run
    gesture: bool = False                       # `movements` are an expressive gesture for the reply, not movements the user asked for
