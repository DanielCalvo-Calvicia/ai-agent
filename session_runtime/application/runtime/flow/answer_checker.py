from session_runtime.application.runtime.llm.step_caller import StepCaller
from session_runtime.application.runtime.steps.runtime_prompts.answer_checker_prompt import AnswerCheckerPrompt
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.answer_check import Check


# Used by: `ResumeHandler`, `FlowBuilder`.
# Path: session_runtime/application/runtime/flow/resume_handler.py, session_runtime/application/selector/flow_builder.py
# Used for: The user replied to a question of the assistant.
class AnswerChecker:
    """The user replied to a question of the assistant. One call says what the reply is: the answer, a yes or a no, a reply that does not answer, or a request to
    stop. The verdict is always one that fits the kind of question that was asked (`Check.fitted_to`): a yes to a question for information is the answer, and a no only
    means something to a question for a yes or a no. A verdict that is not one of the five is a reply that does not answer."""

    _caller: StepCaller
    _prompt: AnswerCheckerPrompt

    def __init__(self, caller: StepCaller, prompt: AnswerCheckerPrompt) -> None:
        self._caller = caller
        self._prompt = prompt

    def check(self, paused: PausedRun, user_reply: str) -> Check:
        response = self._caller.call(
            AnswerCheckerPrompt.STEP_NAME,
            AnswerCheckerPrompt.STEP_ID,
            AnswerCheckerPrompt.PROMPT_FILE,
            AnswerCheckerPrompt.default_models(),
            AnswerCheckerPrompt.intent(),
            self._prompt.user_message(paused, user_reply),
            AnswerCheckerPrompt.response_format(),
        )
        return Check.from_model(response.raw or {}).fitted_to(paused.kind)
