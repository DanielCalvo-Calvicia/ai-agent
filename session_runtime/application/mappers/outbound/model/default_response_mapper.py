"""The default `Response` of the runtime from the generic response of the engine."""
from session_runtime.application.dtos.outbound.model.model_answer_dto import ModelAnswerDTO
from session_runtime.domain.base_objects.default_response.response import Response


def default_response_of(generic: ModelAnswerDTO) -> Response:
    """The default `Response` of what a model answered: its text, or each part of its JSON object. An answer the domain refuses raises (`InvalidValue`, a `ValueError`): whoever
    calls this decides what to do (the runtime asks the same model again, then fails as `BAD_ANSWER`)."""
    usage = {
        "prompt_tokens": generic.prompt_tokens,
        "completion_tokens": generic.completion_tokens,
        "total_tokens": generic.total_tokens,
    }
    if generic.raw is not None:
        return Response.from_model_json(generic.raw, usage)
    return Response.from_model_json(generic.text or "", usage)
