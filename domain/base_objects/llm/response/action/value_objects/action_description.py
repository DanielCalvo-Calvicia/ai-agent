from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `Action`; the tests also use it.
# Path: domain/base_objects/llm/response/action/action.py
# Used for: the field `action.description` of the answer schema the models write.
class ActionDescription(NonBlankText):
    """schema: action.description. What the action accomplishes, in words: not blank."""
    label = "Action description"
