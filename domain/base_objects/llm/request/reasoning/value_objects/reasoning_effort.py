from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class ReasoningEffort(ValueEnum):
    """How hard a model that can think is asked to think."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
