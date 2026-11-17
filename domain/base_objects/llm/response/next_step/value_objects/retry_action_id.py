from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class RetryActionId(NonBlankText):
    """schema: next_step.retry_action_id. The id of the action to run again when the status is `retry`: not blank."""
    label = "Retry action id"
