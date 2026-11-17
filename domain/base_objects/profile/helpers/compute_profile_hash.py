import hashlib
import json
from typing import Any, Mapping

from domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from domain.base_objects.profile.profile import SCHEMA_VERSION, Profile
from domain.base_objects.profile.value_objects.profile_hash import ProfileHash

NOT_HASHED = ("token_sha256", "tested")      # the token is a check against a mistake and `tested` is a note: neither changes what a client gets


def compute_profile_hash(
    profile: Profile,
    flows: Mapping[str, Mapping[str, Any]],
    model_sets: Mapping[str, Mapping[str, Any]],
    prompts: Mapping[str, PromptOverride],
) -> ProfileHash:
    """The SHA-256 of the canonical JSON of what the profile is made of, the same algorithm as the old `AssembledProfile.profile_hash`:

    - its own file without the token hash and the `tested` note (with its `schema_version`, as the file has it);
    - the flow FILE it runs (`flows`: the files as read, by name), nothing when it lists its own steps;
    - the model set FILE it names (`model_sets`), nothing when its `models` is a list or not there;
    - the text of its prompt overrides, by step, sorted.

    A model, a step, a tool or a prompt that changes changes the hash; a token does not.
    """
    own = {"schema_version": SCHEMA_VERSION, **profile.to_dict()}
    models = profile.models.set_name.value if profile.models is not None and profile.models.set_name is not None else None
    content = {
        "profile": {key: value for key, value in own.items() if key not in NOT_HASHED},
        "flow": flows.get(profile.flow.value) if profile.flow is not None else None,
        "model_set": model_sets.get(models) if models is not None else None,
        "prompts": {step: {"replace": override.replace, "append": override.append} for step, override in sorted(prompts.items())},
    }
    canonical = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return ProfileHash(hashlib.sha256(canonical.encode("utf-8")).hexdigest())
