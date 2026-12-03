from typing import Any, Dict, List

from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO


# Used by: `DashboardService`.
# Path: session_runtime/application/runtime/dashboard/dashboard_service.py
# Used for: Every prompt in full: the generic rules, what the robot can do, the prompt of each step (the file and its text) and what each profile does to a
# step's prompt (`replace` and `append`).
def prompts_view(snapshot: ConfigurationSnapshotDTO, generic_rules: str, capabilities: str) -> Dict[str, Any]:
    """Every prompt in full: the generic rules, what the robot can do, the prompt of each step (the file and its text) and what each profile does to a step's prompt (`replace` and
    `append`). Not the final text of a step: that is `preview`."""
    configuration = snapshot.configuration
    steps: List[Dict[str, Any]] = []
    for name in sorted(configuration.steps):
        step = configuration.steps[name]
        if step.prompt is None:
            continue
        prompt = configuration.step_prompts.get(name)
        text = ""
        if prompt is not None:
            text = prompt.text
        steps.append({
            "step": name,
            "file": step.prompt.file,
            "text": text,
        })
    profile_changes: List[Dict[str, Any]] = []
    for profile_name in sorted(snapshot.prompt_overrides):
        changes = snapshot.prompt_overrides[profile_name]
        for step_name in sorted(changes):
            profile_changes.append({
                "profile": profile_name,
                "step": step_name,
                "replace": changes[step_name].replace,
                "append": changes[step_name].append,
            })
    return {
        "generic": generic_rules,
        "capabilities": capabilities,
        "steps": steps,
        "profile_changes": profile_changes,
    }
