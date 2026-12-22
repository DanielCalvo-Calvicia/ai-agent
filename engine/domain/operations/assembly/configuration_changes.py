from typing import Dict, Mapping, Tuple

from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.domain.base_objects.agent_configuration.value_objects.configuration_change import ConfigurationChange
from engine.domain.base_objects.agent_configuration.value_objects.packed_assembly import PackedAssembly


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
    model_sets_added, model_sets_removed, model_sets_changed = _names_that_differ(
        old.configuration.model_sets,
        new.configuration.model_sets,
    )
    prompts_added, prompts_removed, prompts_edited = _names_that_differ(
        old.configuration.step_prompts,
        new.configuration.step_prompts,
    )
    old_servers = {}
    for server in old.mcp_servers:
        old_servers[server.name.value] = server
    new_servers = {}
    for server in new.mcp_servers:
        new_servers[server.name.value] = server
    servers_added, servers_removed, servers_changed = _names_that_differ(old_servers, new_servers)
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
        model_sets_added=model_sets_added,
        model_sets_removed=model_sets_removed,
        model_sets_changed=model_sets_changed,
        prompts_changed=tuple(sorted(set(prompts_added) | set(prompts_removed) | set(prompts_edited))),
        servers_added=servers_added,
        servers_removed=servers_removed,
        servers_changed=servers_changed,
    )


def packed_change_between(old: PackedAssembly, new: PackedAssembly) -> ConfigurationChange:
    """What the new packs changed against the old ones, by name: a profile by its public name (`<pack>-<profile>`; changed when its hash changed), every other thing by
    `<pack>/<name>`, so a pack that is added or removed adds or removes all it holds. The same rule as `configuration_change_between`, over every pack."""
    old_flat = _flat_of(old)
    new_flat = _flat_of(new)
    profiles_added, profiles_removed, _ = _names_that_differ(
        old_flat["profiles"],
        new_flat["profiles"],
    )
    profiles_changed = []
    for public_name in new_flat["profiles"]:
        if public_name in old_flat["profiles"] and old.hash_of(public_name) != new.hash_of(public_name):
            profiles_changed.append(public_name)
    flows_added, flows_removed, flows_changed = _names_that_differ(
        old_flat["flows"],
        new_flat["flows"],
    )
    steps_added, steps_removed, steps_changed = _names_that_differ(
        old_flat["steps"],
        new_flat["steps"],
    )
    model_sets_added, model_sets_removed, model_sets_changed = _names_that_differ(
        old_flat["model_sets"],
        new_flat["model_sets"],
    )
    prompts_added, prompts_removed, prompts_edited = _names_that_differ(
        old_flat["prompts"],
        new_flat["prompts"],
    )
    servers_added, servers_removed, servers_changed = _names_that_differ(
        old_flat["servers"],
        new_flat["servers"],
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
        model_sets_added=model_sets_added,
        model_sets_removed=model_sets_removed,
        model_sets_changed=model_sets_changed,
        prompts_changed=tuple(sorted(set(prompts_added) | set(prompts_removed) | set(prompts_edited))),
        servers_added=servers_added,
        servers_removed=servers_removed,
        servers_changed=servers_changed,
    )


def _flat_of(packed: PackedAssembly) -> Dict[str, Dict[str, object]]:
    """Every profile, flow, step, model set, prompt and server of every pack in one map each, under the name that says its pack."""
    flat: Dict[str, Dict[str, object]] = {
        "profiles": {},
        "flows": {},
        "steps": {},
        "model_sets": {},
        "prompts": {},
        "servers": {},
    }
    for pack_name in packed.pack_names:
        assembly = packed.assemblies[pack_name]
        configuration = assembly.configuration
        for name, profile in configuration.profiles.items():
            flat["profiles"][f"{pack_name}-{name}"] = profile
        for name, flow in configuration.flows.items():
            flat["flows"][f"{pack_name}/{name}"] = flow
        for name, step in configuration.steps.items():
            flat["steps"][f"{pack_name}/{name}"] = step
        for name, model_set in configuration.model_sets.items():
            flat["model_sets"][f"{pack_name}/{name}"] = model_set
        for name, prompt in configuration.step_prompts.items():
            flat["prompts"][f"{pack_name}/{name}"] = prompt
        for server in assembly.mcp_servers:
            flat["servers"][f"{pack_name}/{server.name.value}"] = server
    return flat
