from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional

from domain.base_objects._shared.errors.invalid_value import InvalidValue

SOURCE_KEYS = ("file", "text")          # the two ways a profile gives a prompt text
PROMPTS_FOLDER = "prompts/"             # a file must be under it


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
        which, content = ("file", self.file) if self.file is not None else ("text", self.text)
        if not isinstance(content, str) or not content.strip():
            raise InvalidValue(f"The {which} of a prompt reference must be a non-empty text.")
        if which == "file":
            parts = content.replace("\\", "/").split("/")
            if not content.replace("\\", "/").startswith(PROMPTS_FOLDER) or ".." in parts:
                raise InvalidValue("The file of a prompt reference must be a file under prompts/ (for example prompts/profiles/<profile>/<step>.txt).")

    @classmethod
    def from_dict(cls, value: Any) -> "PromptRef":
        """The reference as a profile writes it: an object with exactly one key, `file` or `text`."""
        if not isinstance(value, Mapping) or set(value) - set(SOURCE_KEYS) or len(value) != 1:
            raise InvalidValue('A prompt reference must be {"file": "prompts/..."} or {"text": "..."}.')
        source, content = next(iter(value.items()))
        return cls(**{source: content})

    def to_dict(self) -> Dict[str, str]:
        """As a profile writes it: `{"file": "prompts/..."}` or `{"text": "..."}`."""
        return {"file": self.file} if self.file is not None else {"text": self.text}
