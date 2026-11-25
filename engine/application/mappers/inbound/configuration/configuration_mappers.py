"""What the configuration door says, from the objects of the engine: the description of a snapshot and the result of a reload, as plain data."""
from typing import Optional, Tuple

from engine.application.dtos.inbound.configuration.configuration_description_dto import ConfigurationDescriptionDTO
from engine.application.dtos.inbound.configuration.reload_result_dto import ReloadResultDTO
from engine.domain.base_objects.agent_configuration.value_objects.configuration_change import ConfigurationChange
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot


def description_of(snapshot: ConfigurationSnapshot) -> ConfigurationDescriptionDTO:
    """The names a snapshot holds, with its version and fingerprint. No declaration leaves the engine."""
    configuration = snapshot.assembly.configuration
    return ConfigurationDescriptionDTO(
        version=snapshot.version,
        fingerprint=snapshot.fingerprint,
        profiles=tuple(sorted(configuration.profiles)),
        flows=tuple(sorted(configuration.flows)),
        steps=tuple(sorted(configuration.steps)),
        disabled_profiles=tuple(sorted(configuration.disabled())),
    )


def reload_result_of(status: str, version: int, reason: str, change: Optional[ConfigurationChange], dropped_versions: Tuple[int, ...]) -> ReloadResultDTO:
    """How a reload came out, as plain data (the fields of a `ReloadOutcome`, so a mapper does not import the catalog)."""
    profiles_added = ()
    profiles_removed = ()
    profiles_changed = ()
    if change is not None:
        profiles_added = change.profiles_added
        profiles_removed = change.profiles_removed
        profiles_changed = change.profiles_changed
    return ReloadResultDTO(
        status=status,
        version=version,
        reason=reason,
        profiles_added=profiles_added,
        profiles_removed=profiles_removed,
        profiles_changed=profiles_changed,
        dropped_versions=dropped_versions,
    )
