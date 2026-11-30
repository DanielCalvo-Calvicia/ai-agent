from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `UserGoal`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/user_goal/user_goal.py
# Used for: the field `user_goal.summary` of the answer schema the models write.
class Summary(NonBlankText):
    """schema: user_goal.summary. The goal of the user in one line: not blank."""
    label = "Summary"
