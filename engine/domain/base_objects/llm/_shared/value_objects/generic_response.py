from dataclasses import dataclass
from typing import Any, Mapping, Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.value_objects.response_metadata import ResponseMetadata
from engine.domain.base_objects.llm._shared.value_objects.tokens_usage import TokensUsage


# Used by: `model_call_response_of()`, `generic_response_of()`, `LLMOutboundPort`, `ModelCallService`, `VercelAIAdapter`, `MockLLM`; the tests also use it.
# Path: engine/application/mappers/inbound/model_call/model_call_mappers.py, engine/application/mappers/outbound/model/provider_answer_mapper.py,
# engine/application/ports/outbound/llm_port.py, engine/application/services/model/model_call_service.py, engine/infrastructure/outbound/llm/vercel/adapter.py,
# scripts/mock_llm.py
# Used for: What ONE call to a model gave back, with no meaning given to it: the plain `text` of a call with no structure, or the JSON object the model answered
# (`raw`), the tokens it used and the `metadata` of the call.
@dataclass(frozen=True)
class GenericResponse:
    """What ONE call to a model gave back, with no meaning given to it: the plain `text` of a call with no structure, or the JSON object the model answered (`raw`), the tokens it used
    and the `metadata` of the call. The engine knows nothing of the parts of the answer: whoever asked reads `raw` with its own rules. The user's words may be in it: it is never logged."""
    text: Optional[str] = None
    raw: Optional[Mapping[str, Any]] = None
    tokens_usage: Optional[TokensUsage] = None
    metadata: Optional[ResponseMetadata] = None

    def __post_init__(self) -> None:
        if self.text is not None and self.raw is not None:
            raise InvalidValue("A response is plain text or a JSON object, not both.")
        if self.text is not None and not isinstance(self.text, str):
            raise InvalidValue("The text of a response must be text.")
        if self.raw is not None and not isinstance(self.raw, Mapping):
            raise InvalidValue("The raw answer of a response must be a JSON object.")
        if self.raw is not None:
            object.__setattr__(
                self,
                "raw",
                dict(self.raw),
            )
