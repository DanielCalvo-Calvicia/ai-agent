from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `ExpressionFlowState`, `emotion`, `emotion_result()`, `build_gesture()`, `build_gesture`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/flow_run/entities/expression_flow_state.py,
# session_runtime/domain/base_objects/session_objects/movement/value_objects/emotion.py, session_runtime/domain/operations/flow/emotion_result.py,
# session_runtime/domain/operations/gesture/build_gesture.py
# Used for: The emotion a gesture expresses: the eight values of `schema/response/expression/emotion.schema.json`.
class Emotion(ValueEnum):
    """The emotion a gesture expresses: the eight values of `schema/response/expression/emotion.schema.json`. `calm` is the one to use when there is no clear emotion."""
    JOY = "joy"
    SADNESS = "sadness"
    ANGER = "anger"
    FEAR = "fear"
    SURPRISE = "surprise"
    CURIOSITY = "curiosity"
    AFFECTION = "affection"
    CALM = "calm"


DEFAULT_EMOTION = Emotion.CALM
