from typing import Optional

from domain.base_objects.prompt.value_objects.prompt_override import PromptOverride


def apply_override(step_prompt: Optional[str], override: Optional[PromptOverride]) -> Optional[str]:
    """The step's part of the system prompt with the override applied: replace first, then append.

    No override gives the step's text as it is; an override that only appends to a step with no text gives the appended text.
    The generic rules that stay in front of every prompt are not this function's business: it takes and gives the step's part.
    """
    if override is None:
        return step_prompt
    text = override.replace if override.replace is not None else step_prompt
    if override.append:
        text = f"{text}\n\n{override.append}" if text else override.append
    return text
