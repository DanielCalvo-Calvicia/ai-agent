"""The default `Response` of the runtime from the generic response of the engine."""
from engine.application.dtos.outbound.llm import GenericResponse
from session_runtime.domain.base_objects.default_response.response import Response


def default_response_of(generic: GenericResponse) -> Response:
    """The default `Response` of what a model answered: its text, or each part of its JSON object. An answer the domain refuses raises (`InvalidValue`, a `ValueError`): whoever
    calls this decides what to do (the runtime asks the same model again, then fails as `BAD_ANSWER`)."""
    usage = {
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
    }
    if generic.tokens_usage is not None:
        usage = {
            "prompt_tokens": generic.tokens_usage.prompt_tokens,
            "completion_tokens": generic.tokens_usage.completion_tokens,
            "total_tokens": generic.tokens_usage.total_tokens,
        }
    if generic.raw is not None:
        return Response.from_model_json(generic.raw, usage)
    return Response.from_model_json(generic.text or "", usage)
