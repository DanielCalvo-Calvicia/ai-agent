from dataclasses import dataclass
from typing import Any, Dict, Mapping

from domain.base_objects.llm.response.safety_and_validation.value_objects.requires_confirmation import RequiresConfirmation
from domain.base_objects.llm.response.safety_and_validation.value_objects.sensitive import Sensitive


@dataclass(frozen=True)
class SafetyAndValidation:
    """schema: safety_and_validation. The safety verdict of a plan: does it touch sensitive data, and must the user agree before it runs."""
    sensitive: Sensitive
    requires_confirmation: RequiresConfirmation

    @classmethod
    def of(cls, sensitive: bool, requires_confirmation: bool) -> "SafetyAndValidation":
        return cls(Sensitive(sensitive), RequiresConfirmation(requires_confirmation))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SafetyAndValidation":
        """A part the answer leaves out is false."""
        return cls.of(data.get("sensitive", False), data.get("requires_confirmation", False))

    def to_dict(self) -> Dict[str, bool]:
        return {"sensitive": self.sensitive.value, "requires_confirmation": self.requires_confirmation.value}
