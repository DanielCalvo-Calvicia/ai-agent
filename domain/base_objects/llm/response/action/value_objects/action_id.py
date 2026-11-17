from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class ActionId(NonBlankText):
    """schema: action.id. The identifier of an action, used for dependencies and retries: not blank (that it is unique in a plan is the plan's rule)."""
    label = "Action id"
