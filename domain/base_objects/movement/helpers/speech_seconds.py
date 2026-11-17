from domain.base_objects.movement.value_objects.speech_rate import DEFAULT_SPEECH_RATE, SpeechRate


def speech_seconds(reply: str, rate: SpeechRate = DEFAULT_SPEECH_RATE) -> float:
    """How long the robot takes to say `reply`, from its length (blanks at the ends do not count)."""
    return len(reply.strip()) / rate.chars_per_second
