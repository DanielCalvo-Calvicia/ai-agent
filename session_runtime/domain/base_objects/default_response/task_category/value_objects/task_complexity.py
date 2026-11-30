from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `TaskCategory`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/task_category/task_category.py
# Used for: the field `task_category.complexity` of the answer schema the models write.
class TaskComplexity(ValueEnum):
    """schema: task_category.complexity. How hard a request is, by the depth of reasoning and the number of steps."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
