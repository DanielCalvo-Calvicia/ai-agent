from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `TaskCategory`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/task_category/task_category.py
# Used for: the field `task_category.type` of the answer schema the models write.
class TaskType(ValueEnum):
    """schema: task_category.type. The kind of work a request asks for."""
    ANALYSIS = "analysis"
    DESIGN = "design"
    GENERATION = "generation"
    MODIFICATION = "modification"
    VALIDATION = "validation"
    CLASSIFICATION = "classification"
    ORCHESTRATION = "orchestration"
