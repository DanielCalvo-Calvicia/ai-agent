from typing import Any, List

from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration


# Used by: `DefinitionsService`; the tests also use it.
# Path: engine/application/catalog/definitions_service.py
# Used for: The definitions of a configuration that use one definition, as `<kind>/<name>`, sorted: a prompt file to the steps that name it, a step to the flows
# and the profiles with their own steps that list it, a flow to the profiles that ...
def dependents_of(configuration: AgentConfiguration, kind: str, name: str) -> List[str]:
    """The definitions of a configuration that use one definition, as `<kind>/<name>`, sorted: a prompt file to the steps that name it, a step to the flows and the profiles with their
    own steps that list it, a flow to the profiles that run it (or change it), a model set to the profiles and flows that name it as their models, and an MCP server to the profiles
    and flows whose tools name it. A profile, a price list and the catalog of state fields have none. It reads the declarations as the assembly holds them and changes nothing."""
    found: List[str] = []
    if kind == "prompt":
        for step_name in sorted(configuration.steps):
            step = configuration.steps[step_name]
            if step.prompt is not None and step.prompt.file == name:
                found.append(f"step/{step_name}")
    elif kind == "step":
        for flow_name in sorted(configuration.flows):
            if _lists_step(configuration.flows[flow_name], name):
                found.append(f"flow/{flow_name}")
        for profile_name in sorted(configuration.profiles):
            profile = configuration.profiles[profile_name]
            if profile.flow is None and _lists_step(profile.own_flow, name):
                found.append(f"profile/{profile_name}")
    elif kind == "flow":
        for profile_name in sorted(configuration.profiles):
            profile = configuration.profiles[profile_name]
            runs_it = profile.flow is not None and profile.flow.value == name
            if runs_it or name in profile.flows:
                found.append(f"profile/{profile_name}")
    elif kind == "model_set":
        found.extend(_declarations_that_name(configuration, "models", name))
    elif kind == "mcp_server":
        found.extend(_declarations_that_name(configuration, "tools", name))
    return found


# Used by: `dependents_of()`.
# Path: engine/application/catalog/helpers/dependents_of.py
# Used for: Whether a flow lists a step by that name.
def _lists_step(flow: Any, step_name: str) -> bool:
    """Whether a flow lists a step by that name."""
    for reference in flow.steps:
        if reference.step.value == step_name:
            return True
    return False


# Used by: `dependents_of()`.
# Path: engine/application/catalog/helpers/dependents_of.py
# Used for: The profiles and flows whose declaration has `key` naming `name` (anywhere in it: the profile, a flow change, an override, a step of a flow).
def _declarations_that_name(configuration: AgentConfiguration, key: str, name: str) -> List[str]:
    """The profiles and flows whose declaration has `key` naming `name` (anywhere in it: the profile, a flow change, an override, a step of a flow)."""
    found: List[str] = []
    for flow_name in sorted(configuration.flows):
        if _names(
            configuration.flows[flow_name].to_dict(),
            key,
            name,
        ):
            found.append(f"flow/{flow_name}")
    for profile_name in sorted(configuration.profiles):
        if _names(
            configuration.profiles[profile_name].to_dict(),
            key,
            name,
        ):
            found.append(f"profile/{profile_name}")
    return found


# Used by: `_declarations_that_name()`.
# Path: engine/application/catalog/helpers/dependents_of.py
# Used for: Whether a declaration has `key` holding `name` (the text, or in a list or an object under it) at any depth.
def _names(declaration: Any, key: str, name: str) -> bool:
    """Whether a declaration has `key` holding `name` (the text, or in a list or an object under it) at any depth."""
    if isinstance(declaration, dict):
        for entry_key, entry in declaration.items():
            if entry_key == key and _holds(entry, name):
                return True
            if _names(entry, key, name):
                return True
    elif isinstance(declaration, (list, tuple)):
        for entry in declaration:
            if _names(entry, key, name):
                return True
    return False


# Used by: `_names()`.
# Path: engine/application/catalog/helpers/dependents_of.py
# Used for: Whether an entry is the text `name`, or holds it in a list or an object.
def _holds(entry: Any, name: str) -> bool:
    """Whether an entry is the text `name`, or holds it in a list or an object."""
    if isinstance(entry, str):
        return entry == name
    if isinstance(entry, (list, tuple)):
        for element in entry:
            if _holds(element, name):
                return True
    if isinstance(entry, dict):
        for element in entry.values():
            if _holds(element, name):
                return True
    return False
