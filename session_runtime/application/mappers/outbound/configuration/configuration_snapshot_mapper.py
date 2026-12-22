"""The snapshot of the engine as the runtime holds it."""
from engine.application.dtos.inbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO as EngineConfigurationSnapshotDTO
from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from session_runtime.application.dtos.outbound.configuration.pack_configuration_dto import PackConfigurationDTO


def snapshot_of(engine_snapshot: EngineConfigurationSnapshotDTO) -> ConfigurationSnapshotDTO:
    """The same configuration as the runtime's own plain data: the runtime does not hold a class of the engine's door."""
    packs = {}
    for pack_name, pack in engine_snapshot.packs.items():
        packs[pack_name] = PackConfigurationDTO(
            configuration=pack.configuration,
            profile_hashes=dict(pack.profile_hashes),
            prompt_overrides=pack.prompt_overrides,
        )
    return ConfigurationSnapshotDTO(
        version=engine_snapshot.version,
        configuration=engine_snapshot.configuration,
        profile_hashes=dict(engine_snapshot.profile_hashes),
        prompt_overrides=engine_snapshot.prompt_overrides,
        packs=packs,
    )
