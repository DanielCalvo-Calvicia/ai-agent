from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `ResumeHandler`, `AnswerCheckerPrompt`, `Check`; the tests also use it.
# Path: session_runtime/application/runtime/flow/resume_handler.py, session_runtime/application/runtime/steps/runtime_prompts/answer_checker_prompt.py,
# session_runtime/domain/base_objects/session_objects/flow_run/value_objects/answer_check.py
# Used for: What the next message of the user is, when a run is waiting for an answer: the answer, a yes, a no, something that is not an answer, or a request to
# stop.
class CheckVerdict(ValueEnum):
    """What the next message of the user is, when a run is waiting for an answer: the answer, a yes, a no, something that is not an answer, or a request to stop."""
    ANSWERED = "answered"
    CONFIRMED = "confirmed"
    DECLINED = "declined"
    NOT_ANSWERED = "not_answered"
    STOP = "stop"
