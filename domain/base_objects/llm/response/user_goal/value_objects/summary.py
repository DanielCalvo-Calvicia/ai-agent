from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class Summary(NonBlankText):
    """schema: user_goal.summary. The goal of the user in one line: not blank."""
    label = "Summary"
