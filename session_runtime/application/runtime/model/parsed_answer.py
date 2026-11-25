from dataclasses import dataclass

from engine.application.dtos.outbound.llm import GenericResponse
from session_runtime.domain.base_objects.default_response.response import Response


@dataclass(frozen=True)
class ParsedAnswer:
    """What one successful attempt gave: the default `Response` the runtime read and the generic response of the engine it was read from."""
    response: Response
    generic: GenericResponse
