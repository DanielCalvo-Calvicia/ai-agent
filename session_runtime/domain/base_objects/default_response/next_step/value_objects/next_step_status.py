from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `NextStep`, `FlowState`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/next_step/next_step.py,
# session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py
# Used for: the field `next_step.status` of the answer schema the models write.
class NextStepStatus(ValueEnum):
    """schema: next_step.status. Where a run stands: the six values of the schema. `awaiting_user_input` and `awaiting_confirmation` pause the
    flow, `retry` and `error` ask for the step to run again."""
    PROCEED = "proceed"
    AWAITING_USER_INPUT = "awaiting_user_input"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    RETRY = "retry"
    ERROR = "error"
    COMPLETE = "complete"
