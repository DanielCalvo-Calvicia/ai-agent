from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `NextStep`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/next_step/next_step.py
# Used for: the field `next_step.retry_action_id` of the answer schema the models write.
class RetryActionId(NonBlankText):
    """schema: next_step.retry_action_id. The id of the action to run again when the status is `retry`: not blank."""
    label = "Retry action id"
