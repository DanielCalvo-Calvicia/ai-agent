from domain.base_objects._shared.value_objects.value_enum import ValueEnum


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
