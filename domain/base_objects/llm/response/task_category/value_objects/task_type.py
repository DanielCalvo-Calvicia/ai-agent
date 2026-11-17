from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class TaskType(ValueEnum):
    """schema: task_category.type. The kind of work a request asks for."""
    ANALYSIS = "analysis"
    DESIGN = "design"
    GENERATION = "generation"
    MODIFICATION = "modification"
    VALIDATION = "validation"
    CLASSIFICATION = "classification"
    ORCHESTRATION = "orchestration"
