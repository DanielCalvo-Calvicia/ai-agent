from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue

SOURCE_KEYS = ("file", "text")          # the two ways a profile gives a prompt text
PROMPTS_FOLDER = "prompts/"             # a file must be under it


# Used by: `StepOverride`, `Prompt`, `Step`; the tests also use it.
# Path: engine/domain/base_objects/profile/value_objects/step_override.py, engine/domain/base_objects/prompt/prompt.py, engine/domain/base_objects/step/step.py
# Used for: Where a prompt text comes from: a file under prompts/ (`file`) or text written in the profile itself (`text`), never both.
@dataclass(frozen=True)
class PromptRef:
    """Where a prompt text comes from: a file under prompts/ (`file`) or text written in the profile itself (`text`), never both.

    The text is never built from a request. Reading the file is not done here: the application reads it through its source.
    """
    file: Optional[str] = None
    text: Optional[str] = None

    def __post_init__(self) -> None:
        if (self.file is None) == (self.text is None):
            raise InvalidValue('A prompt reference must be {"file": "prompts/..."} or {"text": "..."}, not both and not neither.')
        if self.file is not None:
            which, content = "file", self.file
        else:
            which, content = "text", self.text
        if not isinstance(content, str) or not content.strip():
            raise InvalidValue(f"The {which} of a prompt reference must be a non-empty text.")
        if which == "file":
            parts = content.replace("\\", "/").split("/")
            if not content.replace("\\", "/").startswith(PROMPTS_FOLDER) or ".." in parts:
                raise InvalidValue("The file of a prompt reference must be a file under prompts/ (for example prompts/profiles/<profile>/<step>.txt).")

    @classmethod
    def from_dict(cls, reference: Any) -> "PromptRef":
        """The reference as a profile writes it: an object with exactly one key, `file` or `text`."""
        if not isinstance(
            reference,
            Mapping,
        ) or set(reference) - set(SOURCE_KEYS) or len(reference) != 1:
            raise InvalidValue('A prompt reference must be {"file": "prompts/..."} or {"text": "..."}.')
        source, content = next(iter(reference.items()))
        return cls(**{source: content})

    def to_dict(self) -> Dict[str, str]:
        """As a profile writes it: `{"file": "prompts/..."}` or `{"text": "..."}`."""
        if self.file is not None:
            return {"file": self.file}
        return {"text": self.text}
