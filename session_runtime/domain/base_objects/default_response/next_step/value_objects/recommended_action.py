from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `NextStep`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/next_step/next_step.py
# Used for: the field `next_step.recommended_action` of the answer schema the models write.
class RecommendedAction(NonBlankText):
    """schema: next_step.recommended_action. What the orchestrator should do next, as an instruction: not blank."""
    label = "Recommended action"
