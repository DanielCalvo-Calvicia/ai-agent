from dataclasses import dataclass
from typing import Any, Dict, Mapping

from domain.base_objects.llm.response.missing_information.value_objects.blocking import Blocking
from domain.base_objects.llm.response.missing_information.value_objects.missing_field import MissingField
from domain.base_objects.llm.response.missing_information.value_objects.why_needed import WhyNeeded


@dataclass(frozen=True)
class MissingInformation:
    """schema: missing_information[]. ONE thing the plan still needs from the user; a Response holds the list of them."""
    field: MissingField
    why_needed: WhyNeeded
    blocking: Blocking

    @classmethod
    def of(cls, field: str, why_needed: str, blocking: bool) -> "MissingInformation":
        return cls(MissingField(field), WhyNeeded(why_needed), Blocking(blocking))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MissingInformation":
        return cls.of(data.get("field", ""), data.get("why_needed", ""), data.get("blocking"))

    def to_dict(self) -> Dict[str, Any]:
        return {"field": self.field.value, "why_needed": self.why_needed.value, "blocking": self.blocking.value}
