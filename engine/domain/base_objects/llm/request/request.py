from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Tuple

from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.selected_model import SelectedModel
from engine.domain.base_objects.llm.request.max_tokens.max_tokens import MaxTokens
from engine.domain.base_objects.llm.request.message.message import Message
from engine.domain.base_objects.llm.request.reasoning.reasoning import ReasoningConfig
from engine.domain.base_objects.llm.request.response_format.response_format import ResponseFormat
from engine.domain.base_objects.llm.request.temperature.temperature import Temperature
from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from engine.domain.base_objects.llm.request.top_p.top_p import TopP

STEP_TEMPERATURE = 1.0          # what every step of a flow asks (the old DEFAULT_TEMPERATURE)
STEP_MAX_TOKENS = 10000         # the most a step may write (the old DEFAULT_MAX_TOKENS)


def _default_temperature() -> Temperature:
    return Temperature(1.0)


def _default_top_p() -> TopP:
    return TopP(1.0)


def _default_max_tokens() -> MaxTokens:
    return MaxTokens(1024)


# Used by: `CallRecorder`, `RecordingModelCaller`, `RequestBuilder`, `reported_input_text()`, `FallbackCaller`, `ModelCaller`, `RetryingCaller`,
# `LLMOutboundPort`, `VercelAIAdapter`, `build_messages()` and 3 more; the tests also use it.
# Path: session_runtime/application/runtime/llm/call_recorder.py, session_runtime/application/runtime/llm/recording_model_caller.py, session_runtime/application/runtime/llm/request_builder.py,
# session_runtime/application/runtime/metrics/helpers/reported_texts.py, session_runtime/application/runtime/model/fallback_caller.py, session_runtime/application/runtime/model/model_caller.py,
# session_runtime/application/runtime/model/retrying_caller.py, engine/application/ports/outbound/llm_port.py and 5 more files
# Used for: What is sent to a model in one LLM call (it was `Payload`): the model, the messages, the sampling, the format of the answer, the tools.
@dataclass(frozen=True)
class Request:
    """What is sent to a model in one LLM call (it was `Payload`): the model, the messages, the sampling, the format of the answer, the tools.

    It is the data of the call only: how it is sent to each provider is the adapter's business.
    """
    intent: Intent
    model: SelectedModel
    system_prompt: Optional[Message]
    message: Message
    reasoning: Optional[ReasoningConfig] = None
    temperature: Temperature = field(default_factory=_default_temperature)
    top_p: Optional[TopP] = field(default_factory=_default_top_p)
    seed: Optional[int] = None
    max_tokens: MaxTokens = field(default_factory=_default_max_tokens)
    response_format: Optional[ResponseFormat] = None
    tools: Tuple[ToolDefinition, ...] = ()
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "tools",
            tuple(self.tools),
        )

    @classmethod
    def for_step(cls, intent: Intent, model: SelectedModel, system_prompt: Optional[Message], message: Message,
                 response_format: Optional[ResponseFormat] = None, tools: Tuple[ToolDefinition, ...] = ()) -> "Request":
        """The request every step of a flow sends: the same sampling (temperature 1.0, up to 10,000 tokens of answer, no `top_p`, no seed, no
        reasoning), only the content changes. The old runner held these two numbers as constants."""
        return cls(
            intent=intent,
            model=model,
            system_prompt=system_prompt,
            message=message,
            reasoning=None,
            temperature=Temperature(STEP_TEMPERATURE),
            top_p=None,
            seed=None,
            max_tokens=MaxTokens(STEP_MAX_TOKENS),
            response_format=response_format,
            tools=tuple(tools),
        )

    def to_dict(self) -> Dict[str, Any]:
        """The call as a plain dictionary in the OpenAI shape: the model, the user message, the sampling, and the tools and the
        format of the answer when there are any. As the old `Payload.to_dict` did, it leaves out the system prompt, the reasoning,
        `top_p`, the seed and the metadata: the adapter of each provider adds what it needs."""
        request_dict: Dict[str, Any] = {
            "model": self.model.id,
            "messages": [self.message.to_dict()],
            "temperature": self.temperature.value,
            "max_tokens": self.max_tokens.value,
        }
        if self.tools:
            request_dict["tools"] = [tool.to_openai_dict() for tool in self.tools]
        if self.response_format:
            request_dict["response_format"] = self.response_format.to_dict()
        return request_dict
