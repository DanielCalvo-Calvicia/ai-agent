from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, Mapping

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.intent.value_objects.confidence import DEFAULT_HIGH_CONFIDENCE, Confidence
from engine.domain.base_objects.llm._shared.intent.value_objects.primary_intent import PrimaryIntent
from engine.domain.base_objects.llm._shared.intent.value_objects.secondary_intents import SecondaryIntents


def _zero_confidence() -> Confidence:
    return Confidence(0.0)


# Used by: `request_of()`, `Request`, `Step`, `RequestBuilder`, `StepCaller`, `AnswerCheckerPrompt`, `Response`, `FlowState`, `ClarificationPrompt`; the tests
# also use it.
# Path: engine/application/mappers/inbound/model_call/model_call_mappers.py, engine/domain/base_objects/llm/request/request.py,
# engine/domain/base_objects/step/step.py, session_runtime/application/runtime/llm/request_builder.py, session_runtime/application/runtime/llm/step_caller.py,
# session_runtime/application/runtime/steps/runtime_prompts/answer_checker_prompt.py, session_runtime/domain/base_objects/default_response/response.py,
# session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py and 1 more files
# Used for: the field `intent` of the answer schema the models write.
@dataclass(frozen=True)
class Intent:
    """schema: intent. What the user is trying to do. The request and the response both carry it, so it lives in llm/_shared."""
    primary: PrimaryIntent
    secondary: SecondaryIntents = field(default_factory=SecondaryIntents)
    confidence: Confidence = field(default_factory=_zero_confidence)

    @classmethod
    def of(cls, primary: str, secondary: Iterable[str] = (), confidence: float = 0.0) -> "Intent":
        """An intent from plain values: the primary as its text, the others as a list, the confidence as a number."""
        if isinstance(
            secondary,
            str,
        ):          # a text is not a list: it must not be split into letters
            raise InvalidValue(f"The secondary intents must be a list of texts, not {secondary!r}.")
        return cls(
            PrimaryIntent.of(primary),
            SecondaryIntents(tuple(secondary)),
            Confidence(confidence),
        )

    @classmethod
    def from_dict(cls, intent_dict: Mapping[str, Any]) -> "Intent":
        """An intent from the object the schema describes (`primary`, `secondary`, `confidence`)."""
        return cls.of(
            intent_dict.get("primary", ""),
            intent_dict.get("secondary", []),
            intent_dict.get("confidence", 0.0),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "primary": self.primary.value,
            "secondary": list(self.secondary.values),
            "confidence": self.confidence.value,
        }

    def is_high_confidence(self, threshold: float = DEFAULT_HIGH_CONFIDENCE) -> bool:
        return self.confidence.is_at_least(threshold)
