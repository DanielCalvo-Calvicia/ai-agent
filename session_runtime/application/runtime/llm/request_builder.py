from typing import Optional, Sequence

from engine.domain.base_objects.llm.request.message.message import Message
from engine.domain.base_objects.llm.request.request import Request
from engine.domain.base_objects.llm.request.message.value_objects.role import Role
from engine.domain.base_objects.llm._shared.value_objects.selected_model import SelectedModel
from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from session_runtime.application.runtime.llm.system_prompt_builder import SystemPromptBuilder
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm.request.max_tokens.max_tokens import MaxTokens
from engine.domain.base_objects.llm.request.response_format.response_format import ResponseFormat
from engine.domain.base_objects.llm.request.temperature.temperature import Temperature
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride


# Used by: `Clarifier`, `StepCaller`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/flow/clarifier.py, session_runtime/application/runtime/llm/step_caller.py,
# session_runtime/application/selector/flow_builder.py
# Used for: The ONE place a `Request` is built (D10): the steps and the clarification both come here, so the sampling and the system prompt scheme are the same
# everywhere.
class RequestBuilder:
    """The ONE place a `Request` is built (D10): the steps and the clarification both come here, so the sampling and the system prompt scheme are the same
    everywhere. Before, the runner built the payload of a step and the clarifier built its own."""

    _prompts: SystemPromptBuilder

    def __init__(self, prompts: SystemPromptBuilder) -> None:
        self._prompts = prompts

    def for_step(self, intent: Intent, model: SelectedModel, user_message: str, prompt_file: Optional[str], step_text: Optional[str] = None,
                 override: Optional[PromptOverride] = None, response_format: Optional[ResponseFormat] = None,
                 tools: Sequence[ToolDefinition] = ()) -> Request:
        """What a step sends: the same sampling (`Request.for_step`), the system prompt of the step, the user message, the format of the answer and, for the
        operator, the tools the model is told about."""
        return Request.for_step(
            intent,
            model,
            self._prompts.build(prompt_file, step_text, override),
            Message.of(Role.USER, user_message),
            response_format,
            tuple(tools),
        )

    def for_text(self, intent: Intent, model: SelectedModel, system_text: str, user_message: str, temperature: float, max_tokens: int) -> Request:
        """A call whose system prompt is a fixed text, with its own sampling and a plain-text answer (the question to the user, phase 99)."""
        return Request(
            intent=intent,
            model=model,
            system_prompt=Message.of(Role.SYSTEM, system_text),
            message=Message.of(Role.USER, user_message),
            reasoning=None,
            temperature=Temperature(temperature),
            top_p=None,
            seed=None,
            max_tokens=MaxTokens(max_tokens),
            response_format=None,
            tools=(),
        )
