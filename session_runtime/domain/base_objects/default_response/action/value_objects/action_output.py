from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `Action`, `ActionResults`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/action/action.py,
# session_runtime/domain/base_objects/session_objects/flow_run/entities/action_results.py
# Used for: the field `action.output` of the answer schema the models write.
class ActionOutput(NonBlankText):
    """schema: action.output. What the action produced, when it worked: not blank. It may hold a tool's answer, so it is never logged."""
    label = "Action output"
