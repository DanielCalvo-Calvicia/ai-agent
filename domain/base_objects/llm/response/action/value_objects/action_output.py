from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class ActionOutput(NonBlankText):
    """schema: action.output. What the action produced, when it worked: not blank. It may hold a tool's answer, so it is never logged."""
    label = "Action output"
