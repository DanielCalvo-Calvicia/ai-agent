from typing import Any, Dict, List, Mapping, Set

from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects.step.value_objects.step_kind import StepKind
from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from session_runtime.domain.operations.models.resolve_models import resolve_models


# Used by: `DashboardService`.
# Path: session_runtime/application/runtime/dashboard/dashboard_service.py
# Used for: The models: for each profile and each step that calls a model, the ordered list (the first answers, the rest are the fallback after a lack of
# capacity) and **the level the choice comes from** (`flows.<flow>.steps.<step>`, ...
def models_view(snapshot: ConfigurationSnapshotDTO, price_list: Any, budget: Mapping[str, Any], retries: Mapping[str, Any]) -> Dict[str, Any]:
    """The models: for each profile and each step that calls a model, the ordered list (the first answers, the rest are the fallback after a lack of capacity) and **the level the
    choice comes from** (`flows.<flow>.steps.<step>`, `overrides.<step>`, `flows.<flow>`, `models`, or `step default`); the model sets; the price of each model that is named
    (USD per million tokens); the budget file; and the retries and waits."""
    configuration = snapshot.configuration
    named: Set[str] = set()
    profiles: List[Dict[str, Any]] = []
    for profile_name in sorted(configuration.profiles):
        profile = configuration.profiles[profile_name]
        flow = configuration.flow_of(profile)
        steps: List[Dict[str, Any]] = []
        for reference in flow.steps:
            step = configuration.step(reference.step.value)
            if step.kind is StepKind.CODE:
                continue
            try:
                models, source = resolve_models(
                    profile,
                    flow.name.value,
                    step.name.value,
                    configuration.model_sets,
                    step.default_models,
                )
            except ConfigError as error:
                steps.append({"step": step.name.value, "error": str(error)})
                continue
            model_ids = models.ids() if models is not None else []
            named.update(model_ids)
            steps.append({
                "step": step.name.value,
                "models": model_ids,
                "source": source,
            })
        profiles.append({
            "profile": profile_name,
            "flow": flow.name.value,
            "steps": steps,
        })
    model_sets: Dict[str, Any] = {}
    for set_name in sorted(configuration.model_sets):
        model_sets[set_name] = configuration.model_sets[set_name].to_dict()
    prices: Dict[str, Any] = {}
    for model_id in sorted(named):
        price = price_list.price_of(model_id)
        if price is not None:
            prices[model_id] = {
                "input_per_million": price.input_per_million,
                "output_per_million": price.output_per_million,
            }
    return {
        "profiles": profiles,
        "model_sets": model_sets,
        "prices": prices,
        "budget": dict(budget),
        "retries": dict(retries),
    }
