from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `ActionResults`, `Action`; the tests also use it.
# Path: domain/base_objects/flow/entities/action_results.py, domain/base_objects/llm/response/action/action.py
# Used for: the field `action.output` of the answer schema the models write.
class ActionOutput(NonBlankText):
    """schema: action.output. What the action produced, when it worked: not blank. It may hold a tool's answer, so it is never logged."""
    label = "Action output"
