"""T-10.5: the system message of a step (the cases of `old/tests/test_prompt_overrides.py` that are about what is sent)."""
import pytest

from engine.application.services.clock.current_date_text import CurrentDateText
from session_runtime.application.runtime.llm.system_prompt_builder import CAPABILITIES_FILE, GENERIC_PROMPT_FILE, SystemPromptBuilder
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from tests.application.fakes import FakeClock, FakeResources

FILES = {
    GENERIC_PROMPT_FILE: "GENERIC RULES",
    CAPABILITIES_FILE: "CAPABILITIES",
    "prompts/step.txt": "STEP FILE TEXT",
}


def _builder(files=None):
    resources = FakeResources(files or FILES)
    return SystemPromptBuilder(
        resources,
        CurrentDateText(FakeClock()),
    ), resources


def test_the_order_is_generic_capabilities_date_and_the_step():
    message, _ = _builder()[0].build("prompts/step.txt").content.value, None
    parts = message.split("\n\n")
    assert parts[0] == "GENERIC RULES" and parts[1] == "CAPABILITIES" and parts[2].startswith("CURRENT DATE AND TIME: Wednesday, 2026-11-18") and parts[3] == "STEP FILE TEXT"


def test_it_is_a_system_message():
    assert _builder()[0].build("prompts/step.txt").role.value == "system"


def test_the_text_the_agent_read_at_start_wins_over_the_file():
    builder, resources = _builder()
    text = builder.build("prompts/step.txt", step_text="TEXT FROM THE AGENT").content.value
    assert text.endswith("TEXT FROM THE AGENT") and "prompts/step.txt" not in resources.reads


def test_without_a_text_the_file_is_read_through_the_resources_for_the_prompts_the_runtime_runs_itself():
    builder, resources = _builder()
    assert builder.build("prompts/step.txt").content.value.endswith("STEP FILE TEXT") and "prompts/step.txt" in resources.reads


def test_a_step_with_no_text_and_no_file_has_only_the_common_parts():
    parts = _builder()[0].build(None).content.value.split("\n\n")
    assert len(parts) == 3


def test_a_replacement_takes_the_place_of_the_step_text_and_the_rest_stays_in_front():
    text = _builder()[0].build(
        "prompts/step.txt",
        override=PromptOverride(replace="REPLACED"),
    ).content.value
    assert text.endswith("REPLACED") and "STEP FILE TEXT" not in text and text.startswith("GENERIC RULES\n\nCAPABILITIES")


def test_an_append_goes_after_the_step_text_with_a_blank_line():
    assert _builder()[0].build(
        "prompts/step.txt",
        override=PromptOverride(append="MORE"),
    ).content.value.endswith("STEP FILE TEXT\n\nMORE")


def test_a_replacement_and_an_append_together():
    assert _builder()[0].build(
        "prompts/step.txt",
        override=PromptOverride(replace="R", append="A"),
    ).content.value.endswith("R\n\nA")


def test_an_append_to_a_step_with_no_text_is_the_appended_text():
    assert _builder()[0].build(
        None,
        override=PromptOverride(append="ONLY"),
    ).content.value.endswith("ONLY")


def test_the_date_is_read_at_every_call():
    builder, _ = _builder()
    clock = builder._date_text._clock
    first = builder.build(None).content.value
    clock.advance(24 * 3600)
    assert builder.build(None).content.value != first


def test_a_missing_common_file_is_an_error_not_an_empty_prompt():
    with pytest.raises(FileNotFoundError):
        _builder({"prompts/step.txt": "x"})[0].build("prompts/step.txt")
