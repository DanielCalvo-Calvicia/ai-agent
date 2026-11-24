from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `TaskCategory`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/task_category/task_category.py
# Used for: the field `task_category.domain` of the answer schema the models write.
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
