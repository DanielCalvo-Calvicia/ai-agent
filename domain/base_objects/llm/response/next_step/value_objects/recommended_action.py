from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class RecommendedAction(NonBlankText):
    """schema: next_step.recommended_action. What the orchestrator should do next, as an instruction: not blank."""
    label = "Recommended action"
