"""The generic response of what a provider answered."""
from typing import Any, Mapping, Optional, Union

from engine.application.dtos.outbound.llm import GenericResponse, ResponseMetadata, TokensUsage


def generic_response_of(
    answer: Union[str, Mapping[str, Any]],
    usage: Mapping[str, Any],
    model: str,
    provider: str,
    duration_ms: int = 0,
    finish_reason: Optional[str] = None,
) -> GenericResponse:
    """The generic response of what a provider answered: plain text, or a JSON object. `usage` needs `prompt_tokens`, `completion_tokens` and `total_tokens`. It converts; it does not
    read the parts of the answer (that is the runtime's `default_response_of`)."""
    metadata = ResponseMetadata(
        model=model,
        provider=provider,
        duration_ms=duration_ms,
        finish_reason=finish_reason,
    )
    tokens_usage = TokensUsage.from_usage(usage)
    if isinstance(answer, str):
        return GenericResponse(
            text=answer,
            tokens_usage=tokens_usage,
            metadata=metadata,
        )
    return GenericResponse(
        raw=answer,
        tokens_usage=tokens_usage,
        metadata=metadata,
    )
