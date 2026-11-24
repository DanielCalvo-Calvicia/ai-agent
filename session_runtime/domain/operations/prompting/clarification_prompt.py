from typing import Sequence

from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.known_models import GoogleModels
from engine.domain.base_objects.model_set.value_objects.fallback_list import FallbackList


# Used by: `Clarifier`; the tests also use it.
# Path: session_runtime/application/runtime/flow/clarifier.py
# Used for: The prompt the runtime runs itself when a flow must pause: it turns the missing inputs into a short message for the user.
class ClarificationPrompt:
    """The prompt the runtime runs itself when a flow must pause: it turns the missing inputs into a short message for the user. It has no prompt file and no
    answer schema (its system prompt is the constant below and it answers with plain text), so it is not built by `RequestBuilder.for_step` but by `for_text`. It
    was `user_clarification.py`."""

    STEP_NAME = "user_clarification"
    STEP_ID = 99
    TEMPERATURE = 0.7
    MAX_TOKENS = 2000
    SYSTEM_PROMPT = ("You are communicating directly with an end user. "
                     "Write a clear, friendly message asking for the information listed below. "
                     "Be concise. Do not expose internal system details.")

    @staticmethod
    def default_models() -> FallbackList:
        return FallbackList.of([GoogleModels.GEMINI_3_1_FLASH_LITE.value])

    @staticmethod
    def intent() -> Intent:
        return Intent.of("clarification_request", [], 1.0)

    @staticmethod
    def user_message(items: Sequence[str]) -> str:
        """What the model is told: the items the user must give, one per line."""
        inputs_text = "\n".join(f"- {missing_input}" for missing_input in items)
        return f"The following information is required from the user:\n{inputs_text}"
