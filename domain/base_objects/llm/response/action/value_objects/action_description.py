from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class ActionDescription(NonBlankText):
    """schema: action.description. What the action accomplishes, in words: not blank."""
    label = "Action description"
