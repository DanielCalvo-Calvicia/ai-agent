from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `UserGoal`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/user_goal/user_goal.py
# Used for: the field `user_goal.expected_outcome` of the answer schema the models write.
class ExpectedOutcome(NonBlankText):
    """schema: user_goal.expected_outcome. The outcome the user wants, the result that would satisfy them. The triage writes it and no later step overwrites it (the reply is `agent_response`). Not blank."""
    label = "Expected outcome"
