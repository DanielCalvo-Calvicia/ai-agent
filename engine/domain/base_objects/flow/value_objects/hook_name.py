from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `Flow`, `PauseMaker`, `ResumeHandler`; the tests also use it.
# Path: engine/domain/base_objects/flow/flow.py, session_runtime/application/runtime/flow/pause_maker.py,
# session_runtime/application/runtime/flow/resume_handler.py
# Used for: The fixed list of names a flow file may use for what is not a step: `on_pause` (turn the missing inputs into a question) and `on_resume` (decide
# whether the next message answers it).
class HookName(ValueEnum):
    """The fixed list of names a flow file may use for what is not a step: `on_pause` (turn the missing inputs into a question) and `on_resume`
    (decide whether the next message answers it). A flow carries them only when one of its steps can ask the user."""
    USER_CLARIFICATION = "user_clarification"
    ANSWER_CHECKER = "answer_checker"
