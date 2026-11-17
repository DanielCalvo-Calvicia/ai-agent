from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class ExpectedOutcome(NonBlankText):
    """schema: user_goal.expected_outcome. The result that would satisfy the user; the last step writes the reply here. Not blank."""
    label = "Expected outcome"
