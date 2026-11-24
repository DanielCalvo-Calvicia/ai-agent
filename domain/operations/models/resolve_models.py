from typing import List, Mapping, Optional, Tuple

from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects.model_set.model_set import ModelSet
from engine.domain.base_objects.model_set.value_objects.fallback_list import FallbackList
from engine.domain.base_objects.model_set.value_objects.model_choice import ModelChoice
from engine.domain.base_objects.profile.profile import Profile

STEP_DEFAULT = "step default"      # the source reported when no level of the profile says anything


def _levels(profile: Profile, flow: str, step: str) -> List[Tuple[str, Optional[ModelChoice]]]:
    """The places a profile may name models for a step, from the most specific to the least."""
    flow_change = profile.flows.get(flow)
    override = profile.overrides.get(step)
    step_choice = None
    flow_choice = None
    if flow_change is not None:
        step_choice = flow_change.step_models.get(step)
        flow_choice = flow_change.models
    override_choice = None
    if override is not None:
        override_choice = override.models
    return [
        (f"flows.{flow}.steps.{step}", step_choice),
        (f"overrides.{step}", override_choice),
        (f"flows.{flow}", flow_choice),
        ("models", profile.models),
    ]


def resolve_models(
    profile: Profile,
    flow: str,
    step: str,
    model_sets: Mapping[str, ModelSet],
    step_default: Optional[FallbackList] = None,
) -> Tuple[Optional[FallbackList], str]:
    """The models that answer a step of a flow for a profile, as an ordered list (the first answers, the rest are the fallback after a lack of capacity), and
    where the choice comes from. The most specific level wins and the WHOLE list is replaced, never added to. From the most to the least specific:

    1. `flows.<flow>.steps.<step>.models`: that step, in that flow
    2. `overrides.<step>.models`: that step, in every flow
    3. `flows.<flow>.models`: every step of that flow
    4. `models`: every step
    5. the default models of the step (`step_default`), when no level says anything

    A level is a list of model ids, or the name of a model set: its entry for the step, else its `default`. A set with nothing for the step lets the next level
    decide. A name that is not in `model_sets` raises ConfigError. With no level and no `step_default` the list is None. The source reads `overrides.<step>`,
    `models (set claude_mixed)`... or `step default`.
    """
    for source, choice in _levels(profile, flow, step):
        if choice is None:
            continue
        if choice.set_name is not None:
            name = choice.set_name.value
            if name not in model_sets:
                raise ConfigError(f"{source}: unknown model set {name!r}. Model sets: {', '.join(model_sets) or 'none'}")
            models = model_sets[name].models_for(step)
            if models is not None:
                return models, f"{source} (set {name})"
        else:
            return choice.models, source
    return step_default, STEP_DEFAULT
