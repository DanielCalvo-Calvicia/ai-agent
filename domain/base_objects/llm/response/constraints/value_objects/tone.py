from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class Tone(ValueEnum):
    """schema: constraints.tone. The style of the reply."""
    FORMAL = "formal"
    NEUTRAL = "neutral"
    CASUAL = "casual"
    TECHNICAL = "technical"
