from typing import Dict

from session_runtime.application.runtime.llm.schemas.answer_schema import AnswerSchema
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.check_verdict import CheckVerdict
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.known_models import GoogleModels
from engine.domain.base_objects.llm.request.response_format.response_format import ResponseFormat
from engine.domain.base_objects.model_set.value_objects.fallback_list import FallbackList


# Used by: `AnswerChecker`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/flow/answer_checker.py, session_runtime/application/selector/flow_builder.py
# Used for: The prompt the runtime runs itself when the user replied to a question of the assistant: was it the answer, a yes or a no, a reply that does not
# answer, or a request to stop? Any flow that pauses uses it.
class AnswerCheckerPrompt:
    """The prompt the runtime runs itself when the user replied to a question of the assistant: was it the answer, a yes or a no, a reply that does not answer, or
    a request to stop? Any flow that pauses uses it. It has models (the model sets name it) and a prompt file but no `step_defs` file, and a profile cannot change
    its prompt (`operations/assembly/runtime_steps.py`). It was `make_answer_checker`, a `PhaseSpec`."""

    STEP_NAME = "answer_checker"
    STEP_ID = 9
    PROMPT_FILE = "prompts/9_answer_checker.txt"
    FORMAT_NAME = "answer_checker_phase9_response_format"
    REQUIRED = ("verdict", "answer", "message_to_user")
    PROPERTIES: Dict[str, dict] = {
        "verdict": {
            "type": "string",
            "enum": [verdict.value for verdict in CheckVerdict],
            "description": "What the user's reply is",
        },
        "answer": {
            "type": "string",
            "description": "For 'answered': the information the user gave, restated clearly. Otherwise empty",
        },
        "message_to_user": {
            "type": "string",
            "description": "For 'not_answered': a short message saying what is still needed. Otherwise empty",
        },
    }

    _text: ModelInputText

    def __init__(self, text: ModelInputText) -> None:
        self._text = text

    @staticmethod
    def default_models() -> FallbackList:
        return FallbackList.of([GoogleModels.GEMINI_3_1_FLASH_LITE.value])

    @staticmethod
    def intent() -> Intent:
        return Intent.of("clarification_request", [], 0.9)

    @classmethod
    def response_format(cls) -> ResponseFormat:
        return ResponseFormat.of(
            cls.FORMAT_NAME,
            AnswerSchema.object_of(cls.REQUIRED, cls.PROPERTIES),
        )

    def user_message(self, paused: PausedRun, user_reply: str) -> str:
        """What the checker is told: the kind of question, what was asked, the items it wanted, the original request and the reply. The user's words: never logged."""
        return self._text.of({
            "kind": paused.kind.value,
            "question_asked": paused.question,
            "requested_items": paused.requested_items,
            "original_request": paused.state.message,
            "user_reply": user_reply,
        })
