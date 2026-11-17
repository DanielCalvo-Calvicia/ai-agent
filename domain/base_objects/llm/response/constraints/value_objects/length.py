from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class Length(ValueEnum):
    """schema: constraints.length. How long the reply is expected to be."""
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"
