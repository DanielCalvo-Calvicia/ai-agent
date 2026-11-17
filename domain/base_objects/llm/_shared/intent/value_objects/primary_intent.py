from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class PrimaryIntent(ValueEnum):
    """schema: intent.primary. What the user is mainly trying to do: the six values of the schema, no others."""
    INFORMATION_REQUEST = "information_request"
    TASK_EXECUTION = "task_execution"
    CONTENT_GENERATION = "content_generation"
    DECISION_SUPPORT = "decision_support"
    CLARIFICATION_REQUEST = "clarification_request"
    SYSTEM_OPERATION = "system_operation"
