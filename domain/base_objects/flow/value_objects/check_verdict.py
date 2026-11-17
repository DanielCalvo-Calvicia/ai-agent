from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class CheckVerdict(ValueEnum):
    """What the next message of the user is, when a run is waiting for an answer: the answer, a yes, a no, something that is not an answer, or a request to stop."""
    ANSWERED = "answered"
    CONFIRMED = "confirmed"
    DECLINED = "declined"
    NOT_ANSWERED = "not_answered"
    STOP = "stop"
