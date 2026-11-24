from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.movement.movement import Movement
from session_runtime.domain.base_objects.session_objects.movement.value_objects.emotion import DEFAULT_EMOTION, Emotion
from session_runtime.domain.base_objects.session_objects.movement.value_objects.intensity import DEFAULT_INTENSITY, Intensity

MAX_IMPROVISED = 3          # the movements the emotion reader may improvise


def emotion_result(state: FlowState, response: Response) -> None:
    """The emotion reader's answer: the emotion and how strong it is (the default for one that is not valid: the reader must never stop a reply) and the few
    movements it suggested on its own."""
    state = ExpressionFlowState.cast(state)
    raw = response.raw or {}

    try:
        state.emotion = Emotion.of(str(raw.get("emotion") or "").strip().lower())
    except ValueError:
        state.emotion = DEFAULT_EMOTION

    try:
        state.intensity = Intensity(int(raw.get("intensity")))
    except (TypeError, ValueError):
        state.intensity = DEFAULT_INTENSITY

    improvised_movements = []
    for improvised_entry in (raw.get("improvised") or []):
        if isinstance(improvised_entry, dict):
            improvised_movements.append(improvised_entry)
    state.improvised = [Movement.from_model_item(improvised_entry) for improvised_entry in improvised_movements[:MAX_IMPROVISED]]
