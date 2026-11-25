from typing import Mapping, Tuple

from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.domain.base_objects.agent_configuration.value_objects.configuration_change import ConfigurationChange


def _names_that_differ(old_objects: Mapping[str, object], new_objects: Mapping[str, object]) -> Tuple[Tuple[str, ...], Tuple[str, ...], Tuple[str, ...]]:
    """`(added, removed, changed)` names between two sets of objects kept by name; an object is changed when it is not equal to the one of the same name."""
    added = []
    changed = []
    for name, new_object in new_objects.items():
        if name not in old_objects:
            added.append(name)
        elif old_objects[name] != new_object:
            changed.append(name)
    removed = []
    for name in old_objects:
        if name not in new_objects:
            removed.append(name)
    return tuple(sorted(added)), tuple(sorted(removed)), tuple(sorted(changed))


def configuration_change_between(old: AssemblyResult, new: AssemblyResult) -> ConfigurationChange:
    """What the new assembly changed against the old one: the profiles (one whose hash changed is changed, so a model, a prompt or a flow it uses counts), the flows and the
    steps."""
    profiles_added, profiles_removed, _ = _names_that_differ(
        old.configuration.profiles,
        new.configuration.profiles,
    )
    profiles_changed = []
    for name in new.configuration.profiles:
        if name in old.configuration.profiles and old.hashes.hash_of(name) != new.hashes.hash_of(name):
            profiles_changed.append(name)
    flows_added, flows_removed, flows_changed = _names_that_differ(
        old.configuration.flows,
        new.configuration.flows,
    )
    steps_added, steps_removed, steps_changed = _names_that_differ(
        old.configuration.steps,
        new.configuration.steps,
    )
    return ConfigurationChange(
        profiles_added=profiles_added,
        profiles_removed=profiles_removed,
        profiles_changed=tuple(sorted(profiles_changed)),
        flows_added=flows_added,
        flows_removed=flows_removed,
        flows_changed=flows_changed,
        steps_added=steps_added,
        steps_removed=steps_removed,
        steps_changed=steps_changed,
    )
