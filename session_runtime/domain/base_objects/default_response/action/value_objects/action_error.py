from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `Action`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/action/action.py
# Used for: the field `action.error` of the answer schema the models write.
class ActionError(NonBlankText):
    """schema: action.error. What went wrong when the action failed: not blank."""
    label = "Action error message"
