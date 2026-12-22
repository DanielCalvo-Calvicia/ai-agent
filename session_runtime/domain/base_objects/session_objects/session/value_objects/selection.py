from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.pack.value_objects.local_profile_name import LocalProfileName
from engine.domain.base_objects.pack.value_objects.pack_name import PackName
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.profile.value_objects.profile_name import ProfileName


# Used by: `ConfigurationSelector`.
# Path: session_runtime/application/selector/configuration_selector.py
# Used for: What a message was given: the profile it runs and the version of the configuration snapshot that profile (with its flow, steps, models and tools)
# comes from.
@dataclass(frozen=True)
class Selection:
    """What a message was given: the profile it runs and the version of the configuration snapshot that profile (with its flow, steps, models and tools) comes from. The run keeps
    that snapshot to its end: a reload changes the messages that start after it, never this one."""
    profile: Profile
    snapshot_version: int
    pack: str = ""            # the pack the profile is in (ADR-025); empty when the service runs on the old `resources/` layout

    def __post_init__(self) -> None:
        if not isinstance(self.profile, Profile):
            raise InvalidValue("A selection needs the Profile the message runs.")
        if isinstance(
            self.snapshot_version,
            bool,
        ) or not isinstance(
            self.snapshot_version,
            int,
        ) or self.snapshot_version < 1:
            raise InvalidValue(f"The version of a snapshot is a whole number of 1 or more, not {self.snapshot_version!r}.")
        if not isinstance(self.pack, str):
            raise InvalidValue("The pack of a selection is text (empty when there are no packs).")

    @property
    def public_name(self) -> ProfileName:
        """What the client calls the profile: `<pack>-<profile>` in a pack, the profile's own name in the old layout."""
        if not self.pack:
            return self.profile.name
        return ProfileName.of_pack(
            PackName(self.pack),
            LocalProfileName(self.profile.name.value),
        )
