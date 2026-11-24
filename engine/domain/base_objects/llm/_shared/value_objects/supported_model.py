from dataclasses import dataclass
from typing import Union

from engine.domain.base_objects.llm._shared.value_objects.known_models import (
    AnthropicModels,
    CohereModels,
    GoogleModels,
    GroqModels,
    MistralModels,
    OllamaModels,
    OpenAIModels,
)


# Used by: `SelectedModel`, `supported_model`; the tests also use it.
# Path: engine/domain/base_objects/llm/_shared/value_objects/selected_model.py, engine/domain/base_objects/llm/_shared/value_objects/supported_model.py
# Used for: The registry of supported providers and their model enums, by provider name.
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
