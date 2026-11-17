from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class TaskDomain(ValueEnum):
    """schema: task_category.domain. The area of work a request belongs to. `communication` and `movement` decide which flow answers."""
    SOFTWARE = "software"
    DATA = "data"
    WRITING = "writing"
    DESIGN = "design"
    RESEARCH = "research"
    OPERATIONS = "operations"
    COMMUNICATION = "communication"
    SYSTEM = "system"
    MOVEMENT = "movement"
