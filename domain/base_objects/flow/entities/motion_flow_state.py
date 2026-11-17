from dataclasses import dataclass, field
from typing import List, Optional

from domain.base_objects.flow.entities.flow_state import FlowState
from domain.base_objects.movement.movement import Movement


@dataclass
class MotionFlowState(FlowState):
    """The state of the movement flow: everything of the shared state (the triage of `identification` filled it), plus the movement sequence."""
    motion_requested: bool = False                                   # whether the user asked for an arm movement (even with a detail still missing)
    movements: List[Movement] = field(default_factory=list)          # the sequence the planner wrote, then the one the validator kept (empty when it refused it)
    motion_rejection: Optional[str] = None                           # a sentence the robot can say when the validator refused the sequence
    spoken_reply: str = ""                                           # the planner's short line: what the robot is about to do, or why it cannot
    speak_movements: bool = True                                     # whether a movement that goes ahead is announced out loud (the client's setting, sent per message)
