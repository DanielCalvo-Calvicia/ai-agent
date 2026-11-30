"""T-09.3: the model ids (base_objects/llm/_shared: known_models, supported_model, selected_model, provider)."""
import dataclasses
from typing import get_args

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.value_objects import known_models
from engine.domain.base_objects.llm._shared.value_objects.known_models import (
    AnthropicModels, CohereModels, GoogleModels, GroqModels, MistralModels, OllamaModels, OpenAIModels)
from engine.domain.base_objects.llm._shared.value_objects.provider import Provider
from engine.domain.base_objects.llm._shared.value_objects.selected_model import SelectedModel, get_selected_model
from engine.domain.base_objects.llm._shared.value_objects.supported_model import ModelIdList, SupportedModel

ENUMS = (
    OpenAIModels,
    GoogleModels,
    AnthropicModels,
    MistralModels,
    GroqModels,
    CohereModels,
    OllamaModels,
)


class TestTheCatalog:
    def test_there_is_one_enum_per_provider_and_the_union_has_them_all(self):
        assert set(get_args(SupportedModel)) == set(ENUMS)

    def test_every_provider_is_in_the_registry(self):
        registry = ModelIdList()
        assert registry.OPENAI is OpenAIModels and registry.GOOGLE is GoogleModels and registry.ANTHROPIC is AnthropicModels
        assert registry.MISTRAL is MistralModels and registry.GROQ is GroqModels and registry.COHERE is CohereModels
        assert registry.OLLAMA is OllamaModels

    def test_no_id_belongs_to_two_providers_so_a_lookup_cannot_be_ambiguous(self):
        ids = []
        for enum in ENUMS:
            for member in enum:
                ids.append(member.value)
        assert len(ids) == len(set(ids))

    def test_the_provider_names_are_the_enum_names_without_models(self):
        enum_names = set()
        for enum in ENUMS:
            name_without_models = enum.__name__.replace("Models", "")
            enum_names.add(name_without_models.upper())
        provider_names = {provider.value for provider in Provider}
        assert enum_names == provider_names

    def test_mistral_has_no_id_on_purpose(self):
        assert list(MistralModels) == []

    def test_the_file_holds_only_the_enums(self):
        classes = set()
        for name, member in vars(known_models).items():
            if isinstance(member, type) and member.__module__ == known_models.__name__:
                classes.add(name)
        assert classes == {enum.__name__ for enum in ENUMS}


class TestGetSelectedModel:
    @pytest.mark.parametrize(
        "model_id, provider",
        [
            ("gemini-3.1-flash-lite", "GOOGLE"),
            ("gemini-3.6-flash", "GOOGLE"),
            ("claude-haiku-5-5", "ANTHROPIC"),
            ("claude-sonnet-5-5", "ANTHROPIC"),
            ("gpt-5.5", "OPENAI"),
            ("openai/gpt-oss-120b", "GROQ"),
            ("command-a-03-2025", "COHERE"),
            ("llama4", "OLLAMA"),
        ],
    )
    def test_an_id_gives_its_model_and_its_provider(self, model_id, provider):
        selected = get_selected_model(model_id)
        assert selected.id == model_id and selected.provider == provider and str(selected) == f"{provider}:{model_id}"

    def test_every_known_id_can_be_looked_up_and_comes_back_as_itself(self):
        for enum in ENUMS:
            for member in enum:
                assert get_selected_model(member.value).model is member

    @pytest.mark.parametrize("model_id", ["", "not-a-model", "GEMINI-3.1-FLASH-LITE", None])
    def test_an_unknown_id_is_refused(self, model_id):
        with pytest.raises(InvalidValue, match="not supported"):
            get_selected_model(model_id)

    def test_the_refusal_is_a_value_error_too(self):
        with pytest.raises(ValueError):
            get_selected_model("nope")


class TestSelectedModel:
    @pytest.mark.parametrize("model", ["gemini-3.1-flash-lite", "a text", 3, None])
    def test_only_a_member_of_an_enum_is_a_model(self, model):
        with pytest.raises(InvalidValue):
            SelectedModel(model)

    def test_the_provider_flags_agree_with_the_enum(self):
        flags = {
            "is_openai": OpenAIModels.GPT_5_5,
            "is_google": GoogleModels.GEMINI_3_1_FLASH_LITE,
            "is_anthropic": AnthropicModels.CLAUDE_HAIKU_5_5,
            "is_groq": GroqModels.GPT_OSS_20B,
            "is_cohere": CohereModels.COMMAND_A,
            "is_ollama": OllamaModels.LLAMA4,
        }
        for flag, member in flags.items():
            selected = SelectedModel(member)
            assert getattr(selected, flag)()
            assert [name for name in flags if getattr(selected, name)()] == [flag]
        assert not any(getattr(
            SelectedModel(GoogleModels.GEMINI_3_6_FLASH),
            name,
        )() for name in (
            "is_mistral",
            "is_local",
        ))

    def test_only_ollama_is_local(self):
        assert SelectedModel(OllamaModels.LLAMA4).is_local()
        assert not SelectedModel(GoogleModels.GEMINI_3_6_FLASH).is_local()

    def test_it_is_immutable_hashable_and_compares_by_value(self):
        first_model = SelectedModel(GoogleModels.GEMINI_3_6_FLASH)
        second_model = SelectedModel(GoogleModels.GEMINI_3_6_FLASH)
        assert first_model == second_model and hash(first_model) == hash(second_model)
        assert first_model != SelectedModel(GoogleModels.GEMINI_3_1_FLASH_LITE)
        with pytest.raises(dataclasses.FrozenInstanceError):
            first_model.model = GoogleModels.GEMINI_3_1_FLASH_LITE
