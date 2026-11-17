from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class ActionError(NonBlankText):
    """schema: action.error. What went wrong when the action failed: not blank."""
    label = "Action error message"
