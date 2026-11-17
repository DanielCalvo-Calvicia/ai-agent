from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class NextStepStatus(ValueEnum):
    """schema: next_step.status. Where a run stands: the six values of the schema. `awaiting_user_input` and `awaiting_confirmation` pause the
    flow, `retry` and `error` ask for the step to run again."""
    PROCEED = "proceed"
    AWAITING_USER_INPUT = "awaiting_user_input"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    RETRY = "retry"
    ERROR = "error"
    COMPLETE = "complete"
