from dataclasses import dataclass
from typing import Optional

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class PromptOverride:
    """What a profile may do to the prompt of one step: replace the step's prompt text, add text after it, or both.

    `overrides.<step>.prompt_replace` and `prompt_append` in a profile. The answer schema is the step's and a profile cannot change
    it, so a replacement never changes the format the answer is read in. The generic rules, the capabilities and the date stay in
    front of every prompt. Both parts are optional and neither may be blank. apply_override says how they combine.
    """
    replace: Optional[str] = None       # the text that takes the place of the step's prompt file
    append: Optional[str] = None        # the text that goes after the step's prompt

    def __post_init__(self) -> None:
        for name in ("replace", "append"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise InvalidValue(f"The {name} of a prompt override must be a text that is not blank, or nothing.")

    def apply(self, step_prompt: Optional[str]) -> Optional[str]:
        """The step's part of the system prompt with this override applied: replace first, then append.

        An override that only appends to a step with no text gives the appended text. The generic rules that stay in front of every prompt are
        not this method's business: it takes and gives the step's part.
        """
        text = self.replace if self.replace is not None else step_prompt
        if self.append:
            text = f"{text}\n\n{self.append}" if text else self.append
        return text
