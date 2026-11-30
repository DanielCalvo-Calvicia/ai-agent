"""The result of a reload as the runtime holds it, from what the engine's door says."""
from engine.application.dtos.inbound.configuration.reload_result_dto import ReloadResultDTO as EngineReloadResultDTO
from session_runtime.application.dtos.outbound.configuration.reload_result_dto import ReloadResultDTO


def reload_result_of(engine_result: EngineReloadResultDTO) -> ReloadResultDTO:
    return ReloadResultDTO(
        status=engine_result.status,
        version=engine_result.version,
        reason=engine_result.reason,
        profiles_added=tuple(engine_result.profiles_added),
        profiles_removed=tuple(engine_result.profiles_removed),
        profiles_changed=tuple(engine_result.profiles_changed),
    )
