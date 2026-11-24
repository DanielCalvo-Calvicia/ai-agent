from typing import Optional

from engine.domain.base_objects.llm.request.message import Message
from engine.domain.base_objects.llm.request.message.value_objects.role import Role
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride


def build_system_prompt(generic_rules: str, capabilities: str, now: str, step_text: Optional[str], override: Optional[PromptOverride] = None) -> Message:
    """The SYSTEM message of a step: the generic rules that apply to every step, what the robot can and cannot do, the current date and time, and then the
    prompt of the step (replaced or added to by the profile's `override`, see `PromptOverride.apply`).

    The texts are given: reading the files of `prompts/` and asking the clock are the application's. A part that is empty is left out; the parts are
    separated by a blank line. The generic rules, the capabilities and the date always stay in front, and the answer schema is the step's: a profile can never
    change the format of an answer.
    """
    if override is not None:
        prompt_text = override.apply(step_text)
    else:
        prompt_text = step_text
    parts = [generic_rules, capabilities, f"CURRENT DATE AND TIME: {now}", prompt_text]
    return Message.of(
        Role.SYSTEM,
        "\n\n".join(part for part in parts if part),
    )
