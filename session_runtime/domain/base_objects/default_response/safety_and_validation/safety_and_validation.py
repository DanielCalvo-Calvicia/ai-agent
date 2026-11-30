from dataclasses import dataclass
from typing import Any, Dict, Mapping

from session_runtime.domain.base_objects.default_response.safety_and_validation.value_objects.requires_confirmation import RequiresConfirmation
from session_runtime.domain.base_objects.default_response.safety_and_validation.value_objects.sensitive import Sensitive


# Used by: `Response`, `FlowState`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/response.py, session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py
# Used for: the field `safety_and_validation` of the answer schema the models write.
@dataclass(frozen=True)
class SafetyAndValidation:
    """schema: safety_and_validation. The safety verdict of a plan: does it touch sensitive data, and must the user agree before it runs."""
    sensitive: Sensitive
    requires_confirmation: RequiresConfirmation

    @classmethod
    def of(cls, sensitive: bool, requires_confirmation: bool) -> "SafetyAndValidation":
        return cls(
            Sensitive(sensitive),
            RequiresConfirmation(requires_confirmation),
        )

    @classmethod
    def from_dict(cls, safety_dict: Mapping[str, Any]) -> "SafetyAndValidation":
        """A part the answer leaves out is false."""
        return cls.of(
            safety_dict.get("sensitive", False),
            safety_dict.get("requires_confirmation", False),
        )

    def to_dict(self) -> Dict[str, bool]:
        return {
            "sensitive": self.sensitive.value,
            "requires_confirmation": self.requires_confirmation.value,
        }
