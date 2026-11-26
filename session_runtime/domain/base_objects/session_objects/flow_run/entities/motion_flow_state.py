from dataclasses import dataclass, field
from typing import List, Optional

from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.movement.movement import Movement


# Used by: `MotionValidator`, `StateInputs`, `new_state`, `movements_of_the_state()`, `motion_plan_result()`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/motion_validator.py, session_runtime/application/selector/state_inputs.py,
# session_runtime/domain/base_objects/session_objects/flow_run/helpers/new_state.py,
# session_runtime/domain/base_objects/session_objects/flow_run/helpers/result_builders.py, session_runtime/domain/operations/flow/motion_plan_result.py
# Used for: The state of the movement flow: everything of the shared state (the triage of `identification` filled it), plus the movement sequence.
@dataclass
class MotionFlowState(FlowState):
    """The state of the movement flow: everything of the shared state (the triage of `identification` filled it), plus the movement sequence."""
    motion_requested: bool = False                                   # whether the user asked for an arm movement (even with a detail still missing)
    movements: List[Movement] = field(default_factory=list)          # the sequence the planner wrote, then the one the validator kept (empty when it refused it)
    motion_rejection: Optional[str] = None                           # a sentence the robot can say when the validator refused the sequence
    spoken_reply: str = ""                                           # the planner's short line: what the robot is about to do, or why it cannot
    speak_movements: bool = True                                     # whether a movement that goes ahead is announced out loud (the client's setting, sent per message)

    @classmethod
    def cast(cls, state: FlowState) -> "MotionFlowState":
        """The movement flow's state. Its steps are typed with the shared state, but the flow always builds a MotionFlowState: anything else is a wiring
        mistake (TypeError)."""
        if not isinstance(state, cls):
            raise TypeError(f"the movement flow needs a MotionFlowState, got {type(state).__name__}")
        return state
