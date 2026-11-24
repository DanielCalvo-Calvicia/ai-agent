from dataclasses import dataclass
from typing import Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.prompt.value_objects.prompt_ref import PromptRef


# Used by: `PromptReader`, `AgentConfiguration`; the tests also use it.
# Path: engine/application/services/files/prompt_reader.py, engine/domain/base_objects/agent_configuration/agent_configuration.py
# Used for: The text of a step's prompt and, when it is known, where it came from (a file under prompts/ or text written in a profile).
@dataclass(frozen=True)
class Prompt:
    """The text of a step's prompt and, when it is known, where it came from (a file under prompts/ or text written in a profile).

    A step with no prompt text has no Prompt at all, so the text is never blank.
    """
    text: str
    source: Optional[PromptRef] = None

    def __post_init__(self) -> None:
        if not isinstance(self.text, str) or not self.text.strip():
            raise InvalidValue("A prompt needs a text that is not blank.")
