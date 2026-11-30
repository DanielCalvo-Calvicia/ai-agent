from dataclasses import dataclass
from typing import Optional, Tuple

from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.domain.base_objects.session_objects.movement.movement import Movement


# Used by: `message_response_of()`, `FlowRunner`, `PauseMaker`, `ResumeHandler`, `ProfileRunner`, `gesture_of_the_state()`, `movements_of_the_state()`,
# `nothing_to_say()`, `reply_of_the_state()`, `result_builder()` and 2 more; the tests also use it.
# Path: session_runtime/application/mappers/inbound/message/message_response_mapper.py, session_runtime/application/runtime/flow/flow_runner.py,
# session_runtime/application/runtime/flow/pause_maker.py, session_runtime/application/runtime/flow/resume_handler.py,
# session_runtime/application/runtime/profile/profile_runner.py, session_runtime/domain/base_objects/session_objects/flow_run/helpers/result_builders.py,
# session_runtime/domain/base_objects/session_objects/flow_run/value_objects/built_flow.py
# Used for: What a flow returns for a message: the reply for the user, the run that is still waiting for them (if any) and, for the movement and expression
# flows, the movements to run.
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

    def as_response(self) -> Optional[Response]:
        """The structured Response a run ends with, or None when it has no `user_goal` (a run of plain code: the movement of a profile that got no
        classification, the gesture). A request adds a history entry only when it has one."""
        if not isinstance(self.state, FlowState) or self.state.user_goal is None:
            return None
        return self.state.as_response()
