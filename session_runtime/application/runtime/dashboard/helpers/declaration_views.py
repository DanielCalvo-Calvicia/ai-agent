from typing import Any, Dict, List, Mapping, Sequence, Tuple

from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO


# Used by: `flows_view()`.
# Path: session_runtime/application/runtime/dashboard/helpers/declaration_views.py
# Used for: The data flow of a flow: for each step in order, what it reads (the key it is told it under, the state field, and **which earlier step wrote that
# field last**, or `input` when none did: the user's message, the history or what the ...
def data_flow_of(flow: Any, steps: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """The data flow of a flow: for each step in order, what it reads (the key it is told it under, the state field, and **which earlier step wrote that field last**, or `input` when
    none did: the user's message, the history or what the client handed over) and what it writes. This is the declaration, not a run; a run's `step_state_written` events say what
    really happened."""
    writers: Dict[str, str] = {}
    flow_view: List[Dict[str, Any]] = []
    for reference in flow.steps:
        step_name = reference.step.value
        step = steps.get(step_name)
        reads: List[Dict[str, Any]] = []
        writes: List[str] = []
        if step is not None:
            for read in step.reads:
                reads.append({
                    "key": read.key,
                    "field": read.field.value,
                    "optional": read.optional,
                    "from": writers.get(read.field.value, "input"),
                })
            for written in step.writes:
                writes.append(written.value)
                writers[written.value] = step_name
        flow_view.append({
            "step": step_name,
            "reads": reads,
            "writes": writes,
        })
    return flow_view


# Used by: `DashboardService`.
# Path: session_runtime/application/runtime/dashboard/dashboard_service.py
# Used for: Every profile: the one that runs with its flow, its hash, whether it needs a token and its declaration as its file has it (the model set, the tools,
# the overrides, the settings, `initial_state`, and the `token` and `token_sha256` ...
def profiles_view(snapshot: ConfigurationSnapshotDTO, disabled: Sequence[Tuple[str, str]]) -> List[Dict[str, Any]]:
    """Every profile: the one that runs with its flow, its hash, whether it needs a token and its declaration as its file has it (the model set, the
    tools, the overrides, the settings, `initial_state`, and the `token` and `token_sha256` the file holds: a development token that only checks that the profile asked is the profile that runs); then the profiles that are disabled and why."""
    configuration = snapshot.configuration
    views: List[Dict[str, Any]] = []
    for name in sorted(configuration.profiles):
        profile = configuration.profiles[name]
        declaration = profile.to_dict()
        views.append({
            "name": name,
            "enabled": True,
            "flow": configuration.flow_of(profile).name.value,
            "profile_hash": snapshot.profile_hashes.get(name, ""),
            "needs_token": profile.token_hash is not None,
            "declaration": declaration,
        })
    for name, reason in disabled:
        views.append({
            "name": name,
            "enabled": False,
            "reason": reason,
        })
    return views


# Used by: `DashboardService`.
# Path: session_runtime/application/runtime/dashboard/dashboard_service.py
# Used for: Every flow: its declaration (the ordered steps with the rules of their place, the tools of the flow and of each step), the names of its steps and
# the data flow between them.
def flows_view(snapshot: ConfigurationSnapshotDTO) -> List[Dict[str, Any]]:
    """Every flow: its declaration (the ordered steps with the rules of their place, the tools of the flow and of each step), the names of its steps and the data flow between them."""
    configuration = snapshot.configuration
    views: List[Dict[str, Any]] = []
    for name in sorted(configuration.flows):
        flow = configuration.flows[name]
        step_names = []
        for reference in flow.steps:
            step_names.append(reference.step.value)
        views.append({
            "name": name,
            "steps": step_names,
            "declaration": flow.to_dict(),
            "data_flow": data_flow_of(flow, configuration.steps),
        })
    return views


# Used by: `DashboardService`.
# Path: session_runtime/application/runtime/dashboard/dashboard_service.py
# Used for: Every step: its kind (a model call, a model call per action, or plain code), what it reads from the state and writes back, its prompt file, whether
# it answers with a schema, the flows that use it and its declaration.
def steps_view(snapshot: ConfigurationSnapshotDTO) -> List[Dict[str, Any]]:
    """Every step: its kind (a model call, a model call per action, or plain code), what it reads from the state and writes back, its prompt file, whether it answers with a schema, the
    flows that use it and its declaration."""
    configuration = snapshot.configuration
    views: List[Dict[str, Any]] = []
    for name in sorted(configuration.steps):
        step = configuration.steps[name]
        reads = []
        for read in step.reads:
            reads.append({
                "key": read.key,
                "field": read.field.value,
                "optional": read.optional,
            })
        writes = []
        for written in step.writes:
            writes.append(written.value)
        used_by = []
        for flow_name in sorted(configuration.flows):
            for reference in configuration.flows[flow_name].steps:
                if reference.step.value == name:
                    used_by.append(flow_name)
        prompt_file = None
        if step.prompt is not None:
            prompt_file = step.prompt.file
        views.append({
            "name": name,
            "kind": step.kind.value,
            "reads": reads,
            "writes": writes,
            "prompt_file": prompt_file,
            "has_schema": step.answer is not None,
            "used_by_flows": used_by,
            "declaration": step.to_dict(),
        })
    return views
