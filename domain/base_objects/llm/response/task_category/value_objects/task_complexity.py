from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class TaskComplexity(ValueEnum):
    """schema: task_category.complexity. How hard a request is, by the depth of reasoning and the number of steps."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
