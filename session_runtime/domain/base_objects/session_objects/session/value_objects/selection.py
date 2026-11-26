from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.profile.profile import Profile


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
