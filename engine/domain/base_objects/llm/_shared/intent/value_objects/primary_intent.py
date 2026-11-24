from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `Intent`; the tests also use it.
# Path: engine/domain/base_objects/llm/_shared/intent/intent.py
# Used for: the field `intent.primary` of the answer schema the models write.
class PrimaryIntent(ValueEnum):
    """schema: intent.primary. What the user is mainly trying to do: the six values of the schema, no others."""
    INFORMATION_REQUEST = "information_request"
    TASK_EXECUTION = "task_execution"
    CONTENT_GENERATION = "content_generation"
    DECISION_SUPPORT = "decision_support"
    CLARIFICATION_REQUEST = "clarification_request"
    SYSTEM_OPERATION = "system_operation"
