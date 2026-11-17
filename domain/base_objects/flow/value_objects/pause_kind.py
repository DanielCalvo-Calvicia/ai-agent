from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class PauseKind(ValueEnum):
    """What a run that stopped asked the user: for information (`input`), or for a yes or a no before it runs something (`confirmation`)."""
    INPUT = "input"
    CONFIRMATION = "confirmation"
