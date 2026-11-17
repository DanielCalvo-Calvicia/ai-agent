from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class HookName(ValueEnum):
    """The fixed list of names a flow file may use for what is not a step: `on_pause` (turn the missing inputs into a question) and `on_resume`
    (decide whether the next message answers it). A flow carries them only when one of its steps can ask the user."""
    USER_CLARIFICATION = "user_clarification"
    ANSWER_CHECKER = "answer_checker"
