from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `Constraints`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/constraints/constraints.py
# Used for: the field `constraints.tone` of the answer schema the models write.
class Tone(ValueEnum):
    """schema: constraints.tone. The style of the reply."""
    FORMAL = "formal"
    NEUTRAL = "neutral"
    CASUAL = "casual"
    TECHNICAL = "technical"
