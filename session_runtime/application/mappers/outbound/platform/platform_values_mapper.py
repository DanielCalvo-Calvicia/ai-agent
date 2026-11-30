"""The settings of the platform as the runtime holds them, from what the engine's door says."""
from engine.application.dtos.inbound.platform.platform_values_dto import PlatformValuesDTO as EnginePlatformValuesDTO
from session_runtime.application.dtos.outbound.platform.platform_values_dto import PlatformValuesDTO


def platform_values_of(engine_values: EnginePlatformValuesDTO) -> PlatformValuesDTO:
    """The same numbers as the runtime's own plain data: the runtime does not hold a class of the engine's door."""
    return PlatformValuesDTO(
        history_turns=engine_values.history_turns,
        max_attempts=engine_values.max_attempts,
        retry_wait_seconds=engine_values.retry_wait_seconds,
        speech_chars_per_second=engine_values.speech_chars_per_second,
        gesture_seed=engine_values.gesture_seed,
        max_mcp_calls=engine_values.max_mcp_calls,
        parallel_actions=engine_values.parallel_actions,
    )
