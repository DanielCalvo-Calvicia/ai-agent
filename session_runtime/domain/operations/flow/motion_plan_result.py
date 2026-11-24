from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState
from session_runtime.domain.base_objects.session_objects.movement.movement import Movement


def motion_plan_result(state: FlowState, response: Response) -> None:
    """The motion planner's answer: whether a movement was asked, the sequence as it wrote it (the validator refuses what cannot be done), its line to say and
    the next step."""
    state = MotionFlowState.cast(state)
    raw = response.raw or {}
    state.motion_requested = bool(raw.get("is_motion_request", False))
    movements = []
    for movement_entry in (raw.get("movements") or []):
        if isinstance(movement_entry, dict):
            movements.append(Movement.from_model_item(movement_entry))
    state.movements = movements
    state.spoken_reply = str(raw.get("spoken_reply") or "")
    state.next_step = response.next_step
