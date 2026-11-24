from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `Action`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/action/action.py
# Used for: the field `action.id` of the answer schema the models write.
class ActionId(NonBlankText):
    """schema: action.id. The identifier of an action, used for dependencies and retries: not blank (that it is unique in a plan is the plan's rule)."""
    label = "Action id"
