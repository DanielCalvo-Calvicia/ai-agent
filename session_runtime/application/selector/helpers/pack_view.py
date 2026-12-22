from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO


# Used by: `DashboardService`, `ConfigurationSelector`.
# Path: session_runtime/application/runtime/dashboard/dashboard_service.py, session_runtime/application/selector/configuration_selector.py
# Used for: The snapshot as ONE pack sees it (ADR-025): the configuration, the hashes and the prompt overrides of that pack with their names local to it, which
# is the shape everything under the selector and the dashboard reads.
def pack_view_of(snapshot: ConfigurationSnapshotDTO, pack_name: str) -> ConfigurationSnapshotDTO:
    """The snapshot as ONE pack sees it (ADR-025): the configuration, the hashes and the prompt overrides of that pack with their names local to it, which is the shape everything
    under the selector and the dashboard reads. Same version, so pinning and pauses are unchanged. KeyError when the snapshot has no such pack."""
    pack = snapshot.packs[pack_name]
    return ConfigurationSnapshotDTO(
        version=snapshot.version,
        configuration=pack.configuration,
        profile_hashes=dict(pack.profile_hashes),
        prompt_overrides=pack.prompt_overrides,
    )
