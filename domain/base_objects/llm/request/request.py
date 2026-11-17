from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Tuple

from domain.base_objects.llm._shared.intent.intent import Intent
from domain.base_objects.llm._shared.value_objects.selected_model import SelectedModel
from domain.base_objects.llm.request.max_tokens.max_tokens import MaxTokens
from domain.base_objects.llm.request.message.message import Message
from domain.base_objects.llm.request.reasoning.reasoning import ReasoningConfig
from domain.base_objects.llm.request.response_format.response_format import ResponseFormat
from domain.base_objects.llm.request.temperature.temperature import Temperature
from domain.base_objects.llm.request.tool.tool import ToolDefinition
from domain.base_objects.llm.request.top_p.top_p import TopP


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
    temperature: Temperature = field(default_factory=lambda: Temperature(1.0))
    top_p: Optional[TopP] = field(default_factory=lambda: TopP(1.0))
    seed: Optional[int] = None
    max_tokens: MaxTokens = field(default_factory=lambda: MaxTokens(1024))
    response_format: Optional[ResponseFormat] = None
    tools: Tuple[ToolDefinition, ...] = ()
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "tools", tuple(self.tools))

    def to_dict(self) -> Dict[str, Any]:
        """The call as a plain dictionary in the OpenAI shape: the model, the user message, the sampling, and the tools and the
        format of the answer when there are any. As the old `Payload.to_dict` did, it leaves out the system prompt, the reasoning,
        `top_p`, the seed and the metadata: the adapter of each provider adds what it needs."""
        data: Dict[str, Any] = {
            "model": self.model.id,
            "messages": [self.message.to_dict()],
            "temperature": self.temperature.value,
            "max_tokens": self.max_tokens.value,
        }
        if self.tools:
            data["tools"] = [tool.to_openai_dict() for tool in self.tools]
        if self.response_format:
            data["response_format"] = self.response_format.to_dict()
        return data
