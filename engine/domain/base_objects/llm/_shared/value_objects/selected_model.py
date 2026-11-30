from dataclasses import dataclass
from enum import Enum
from typing import get_args

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.value_objects.provider import Provider
from engine.domain.base_objects.llm._shared.value_objects.supported_model import ModelIdList, SupportedModel


# Used by: `get_selected_model()`, `Request`, `FallbackList`, `_is_cohere()`, `_is_google()`, `_is_groq()`, `_is_mistral()`, `_is_ollama()`,
# `openai_compatible_credentials()`, `routes` and 7 more; the tests also use it.
# Path: engine/domain/base_objects/llm/_shared/value_objects/selected_model.py, engine/domain/base_objects/llm/request/request.py,
# engine/domain/base_objects/model_set/value_objects/fallback_list.py, engine/infrastructure/outbound/llm/shared/providers/routes.py,
# engine/infrastructure/outbound/llm/vercel/models.py, session_runtime/application/runtime/llm/call_recorder.py,
# session_runtime/application/runtime/llm/recording_model_caller.py, session_runtime/application/runtime/llm/request_builder.py and 3 more files
# Used for: One selected LLM model: immutable, comparable by value, hashable and aware of its provider.
@dataclass(frozen=True)
class SelectedModel:
    """One selected LLM model: immutable, comparable by value, hashable and aware of its provider."""

    model: SupportedModel

    def __post_init__(self) -> None:
        if not isinstance(self.model, Enum):
            raise InvalidValue("Model not supported: a model is a member of one of the enums of known_models.")

    @property
    def id(self) -> str:
        """The raw model string, as the provider knows it."""
        return self.model.value

    @property
    def provider(self) -> str:
        """The provider name in upper case (OPENAI, GOOGLE...), taken from the enum the model belongs to."""
        return Provider(self.model.__class__.__name__.replace("Models", "").upper()).value

    def is_openai(self) -> bool:
        return isinstance(self.model, ModelIdList.OPENAI)

    def is_google(self) -> bool:
        return isinstance(self.model, ModelIdList.GOOGLE)

    def is_anthropic(self) -> bool:
        return isinstance(self.model, ModelIdList.ANTHROPIC)

    def is_mistral(self) -> bool:
        return isinstance(self.model, ModelIdList.MISTRAL)

    def is_groq(self) -> bool:
        return isinstance(self.model, ModelIdList.GROQ)

    def is_cohere(self) -> bool:
        return isinstance(self.model, ModelIdList.COHERE)

    def is_ollama(self) -> bool:
        return isinstance(self.model, ModelIdList.OLLAMA)

    def is_local(self) -> bool:
        return self.is_ollama()

    def __str__(self) -> str:
        return f"{self.provider}:{self.id}"


def get_selected_model(model_id: str) -> SelectedModel:
    """The model whose id is `model_id`, looked up in the enum of every provider. InvalidValue when no provider has it."""
    for enum_class in get_args(SupportedModel):
        try:
            return SelectedModel(model=enum_class(model_id))
        except (ValueError, TypeError):
            # Not in this enum, try the next one. A provider with no member yet (MistralModels) raises too.
            continue
    raise InvalidValue(f"Model not supported: {model_id!r} is not an id of known_models.")
