from typing import Dict, Mapping

from engine.domain.base_objects._shared.value_objects.config_snapshot import ConfigSnapshot
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride


# Used by: `AgentAssembler`, `AssemblyResult`; the tests also use it.
# Path: application/engine/assembly/agent_assembler.py, engine/domain/base_objects/agent_configuration/value_objects/assembly_result.py
# Used for: The hash of each profile, worked out ONCE at start: the SHA-256 of what the profile is made of (its file without the token hash and the `tested`
# note, the flow file it runs, the model set it names and the text of its prompt ...
class ProfileHashBook:
    """The hash of each profile, worked out ONCE at start: the SHA-256 of what the profile is made of (its file without the token hash and the `tested` note, the flow file it
    runs, the model set it names and the text of its prompt overrides). A model, a step, a tool or a prompt that changes changes the hash; a token does not. It is the same
    algorithm as the old one (`Profile.compute_hash`), and every metric and trace carries it."""

    _hashes: Dict[str, str]

    def __init__(self, hashes: Mapping[str, str]) -> None:
        self._hashes = dict(hashes)

    @classmethod
    def of(cls, profiles: Mapping[str, Profile], snapshot: ConfigSnapshot, overrides: Mapping[str, Mapping[str, PromptOverride]]) -> "ProfileHashBook":
        return cls({name: profile.compute_hash(
            snapshot.flows,
            snapshot.model_sets,
            overrides.get(name, {}),
        ).value for name, profile in profiles.items()})

    def hash_of(self, profile_name: str) -> str:
        """The hash of a profile, or an empty text for a name that has none (a profile that was disabled)."""
        return self._hashes.get(profile_name, "")

    def names(self):
        return tuple(self._hashes)
