"""T-12.13: the difference of two assemblies, by name."""
import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.agent_configuration.value_objects.configuration_change import ConfigurationChange
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot
from engine.domain.operations.assembly.configuration_changes import configuration_change_between
from tests.application.engine.assembly.helpers import assembler, broken


def test_the_same_assembly_changes_nothing():
    assembly = assembler().assemble()
    assert configuration_change_between(assembly, assembly).is_empty()


def test_a_profile_that_is_gone_is_removed_and_one_that_changed_is_changed():
    old = assembler().assemble()

    def change(items, prompts):
        del items["profiles"]["chat"]
        items["profiles"]["special"]["models"] = "claude_haiku"

    new = broken(change).assemble()
    difference = configuration_change_between(old, new)
    assert difference.profiles_removed == ("chat",) and difference.profiles_changed == ("special",) and difference.profiles_added == ()
    assert not difference.is_empty()


def test_a_step_that_changed_is_changed():
    old = assembler().assemble()

    def change(items, prompts):
        items["step_defs"]["triage_specialist"]["about"] = "something else"

    new = broken(change).assemble()
    assert "triage_specialist" in configuration_change_between(old, new).steps_changed


def test_the_names_must_be_lists_of_names_that_are_not_blank():
    with pytest.raises(InvalidValue):
        ConfigurationChange(profiles_added="chat")
    with pytest.raises(InvalidValue):
        ConfigurationChange(flows_removed=(" ",))


@pytest.mark.parametrize("version", [0, -1, True, "1"])
def test_a_snapshot_needs_a_version_of_one_or_more(version):
    with pytest.raises(InvalidValue):
        ConfigurationSnapshot(
            version,
            assembler().assemble(),
            "f",
        )
