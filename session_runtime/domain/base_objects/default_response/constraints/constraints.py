from dataclasses import dataclass
from typing import Any, Dict, Mapping

from session_runtime.domain.base_objects.default_response.constraints.value_objects.language import Language
from session_runtime.domain.base_objects.default_response.constraints.value_objects.length import Length
from session_runtime.domain.base_objects.default_response.constraints.value_objects.output_format import OutputFormat
from session_runtime.domain.base_objects.default_response.constraints.value_objects.tone import Tone


# Used by: `Response`, `FlowState`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/response.py, session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py
# Used for: the field `constraints` of the answer schema the models write.
@dataclass(frozen=True)
class Constraints:
    """schema: constraints. What the user asked of the answer: its format, language, tone and length. All four, as the schema requires.

    (The old code let an empty text through for each, a language out of five and the tone `informal`; the schema says otherwise,
    and no step asks for this part today.)
    """
    output_format: OutputFormat
    language: Language
    tone: Tone
    length: Length

    @classmethod
    def of(cls, format: str, language: str, tone: str, length: str) -> "Constraints":
        return cls(
            OutputFormat.of(format),
            Language(language),
            Tone.of(tone),
            Length.of(length),
        )

    @classmethod
    def from_dict(cls, constraints_dict: Mapping[str, Any]) -> "Constraints":
        return cls.of(
            constraints_dict.get("format", ""),
            constraints_dict.get("language", ""),
            constraints_dict.get("tone", ""),
            constraints_dict.get("length", ""),
        )

    def to_dict(self) -> Dict[str, str]:
        return {
            "format": self.output_format.value,
            "language": self.language.value,
            "tone": self.tone.value,
            "length": self.length.value,
        }
