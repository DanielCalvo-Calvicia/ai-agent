from dataclasses import dataclass
from typing import Any, Mapping, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.pack.value_objects.local_profile_name import LocalProfileName
from engine.domain.base_objects.pack.value_objects.pack_name import PackName
from engine.domain.base_objects.pack.value_objects.required_env import RequiredEnv

# The keys of a `pack.json`. Another key is a typo and is refused.
KNOWN_KEYS = (
    "requires_env",
)


# Used by: `PackAssembler`, `PackedAssembly`, `PackListing`, `PackConfigSource`; the tests also use it.
# Path: engine/application/assembly/pack_assembler.py, engine/domain/base_objects/agent_configuration/value_objects/packed_assembly.py,
# engine/domain/base_objects/pack/value_objects/pack_listing.py, engine/infrastructure/outbound/config/pack_config_source.py
# Used for: The DECLARATION of a pack (a folder of `packs/`, or a package): its name, the environment variables it needs and the names of its profiles.
@dataclass(frozen=True)
class Pack:
    """The DECLARATION of a pack (a folder of `packs/`, or a package): its name, the environment variables it needs and the names of its profiles.

    A pack is self-contained (ADR-025): everything it uses is inside it, and the only name that crosses packs is a profile's public name
    (`<pack>-<profile>`, built by `ProfileName.of_pack`). The profiles are listed by their name inside the pack. It runs nothing and opens no file: finding
    the folder, reading `pack.json` and assembling what is inside are the application's. The `pack.json` is optional; a pack with no file needs no variable.
    """
    name: PackName
    requires_env: RequiredEnv = RequiredEnv()
    profiles: Tuple[LocalProfileName, ...] = ()

    def __post_init__(self) -> None:
        profiles = tuple(self.profiles)
        listed_names = [profile.value for profile in profiles]
        if len(set(listed_names)) != len(listed_names):
            raise InvalidValue(f"a profile is listed twice in the pack {self.name.value!r}: {listed_names}")
        object.__setattr__(
            self,
            "profiles",
            profiles,
        )

    @classmethod
    def from_dict(cls, name: PackName, content: Mapping[str, Any], profiles: Tuple[LocalProfileName, ...] = ()) -> "Pack":
        """A pack from the content of its `pack.json` (an empty object when the file is missing) and the profiles found inside it."""
        if not isinstance(content, Mapping):
            raise InvalidValue("pack.json must be an object")
        for key in content:
            if key not in KNOWN_KEYS:
                raise InvalidValue(f"pack.json has an unknown key {key!r}; the keys are {list(KNOWN_KEYS)}")
        listed_names = content.get("requires_env", ())
        if isinstance(listed_names, list):
            listed_names = tuple(listed_names)
        return cls(
            name=name,
            requires_env=RequiredEnv(listed_names),
            profiles=profiles,
        )

    @property
    def is_default(self) -> bool:
        return self.name.is_default
