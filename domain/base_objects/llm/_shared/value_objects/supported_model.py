from dataclasses import dataclass
from typing import Union

from domain.base_objects.llm._shared.value_objects.known_models import (
    AnthropicModels,
    CohereModels,
    GoogleModels,
    GroqModels,
    MistralModels,
    OllamaModels,
    OpenAIModels,
)


@dataclass(frozen=True)
class ModelIdList:
    """The registry of supported providers and their model enums, by provider name."""
    OPENAI: type[OpenAIModels] = OpenAIModels
    GOOGLE: type[GoogleModels] = GoogleModels
    ANTHROPIC: type[AnthropicModels] = AnthropicModels
    MISTRAL: type[MistralModels] = MistralModels
    COHERE: type[CohereModels] = CohereModels
    GROQ: type[GroqModels] = GroqModels
    OLLAMA: type[OllamaModels] = OllamaModels


# A model id of any provider: a member of one of the enums of known_models.
SupportedModel = Union[
    ModelIdList.OPENAI,
    ModelIdList.GOOGLE,
    ModelIdList.ANTHROPIC,
    ModelIdList.MISTRAL,
    ModelIdList.COHERE,
    ModelIdList.GROQ,
    ModelIdList.OLLAMA,
]
