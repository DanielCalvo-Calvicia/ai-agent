from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, Mapping

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.llm._shared.intent.value_objects.confidence import DEFAULT_HIGH_CONFIDENCE, Confidence
from domain.base_objects.llm._shared.intent.value_objects.primary_intent import PrimaryIntent
from domain.base_objects.llm._shared.intent.value_objects.secondary_intents import SecondaryIntents


@dataclass(frozen=True)
class Intent:
    """schema: intent. What the user is trying to do. The request and the response both carry it, so it lives in llm/_shared."""
    primary: PrimaryIntent
    secondary: SecondaryIntents = field(default_factory=SecondaryIntents)
    confidence: Confidence = field(default_factory=lambda: Confidence(0.0))

    @classmethod
    def of(cls, primary: str, secondary: Iterable[str] = (), confidence: float = 0.0) -> "Intent":
        """An intent from plain values: the primary as its text, the others as a list, the confidence as a number."""
        if isinstance(secondary, str):          # a text is not a list: it must not be split into letters
            raise InvalidValue(f"The secondary intents must be a list of texts, not {secondary!r}.")
        return cls(PrimaryIntent.of(primary), SecondaryIntents(tuple(secondary)), Confidence(confidence))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Intent":
        """An intent from the object the schema describes (`primary`, `secondary`, `confidence`)."""
        return cls.of(data.get("primary", ""), data.get("secondary", []), data.get("confidence", 0.0))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "primary": self.primary.value,
            "secondary": list(self.secondary.values),
            "confidence": self.confidence.value,
        }

    def is_high_confidence(self, threshold: float = DEFAULT_HIGH_CONFIDENCE) -> bool:
        return self.confidence.is_at_least(threshold)
