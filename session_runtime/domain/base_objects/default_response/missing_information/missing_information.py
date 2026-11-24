from dataclasses import dataclass
from typing import Any, Dict, Mapping

from session_runtime.domain.base_objects.default_response.missing_information.value_objects.blocking import Blocking
from session_runtime.domain.base_objects.default_response.missing_information.value_objects.missing_field import MissingField
from session_runtime.domain.base_objects.default_response.missing_information.value_objects.why_needed import WhyNeeded


# Used by: `FlowState`, `Response`, `_missing_information_of()`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py, session_runtime/domain/base_objects/default_response/response.py
# Used for: the field `missing_information[]` of the answer schema the models write.
@dataclass(frozen=True)
class MissingInformation:
    """schema: missing_information[]. ONE thing the plan still needs from the user; a Response holds the list of them."""
    field: MissingField
    why_needed: WhyNeeded
    blocking: Blocking

    @classmethod
    def of(cls, field: str, why_needed: str, blocking: bool) -> "MissingInformation":
        return cls(
            MissingField(field),
            WhyNeeded(why_needed),
            Blocking(blocking),
        )

    @classmethod
    def from_dict(cls, missing_dict: Mapping[str, Any]) -> "MissingInformation":
        return cls.of(
            missing_dict.get("field", ""),
            missing_dict.get("why_needed", ""),
            missing_dict.get("blocking"),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "field": self.field.value,
            "why_needed": self.why_needed.value,
            "blocking": self.blocking.value,
        }
