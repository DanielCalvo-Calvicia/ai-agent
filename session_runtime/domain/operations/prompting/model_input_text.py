import dataclasses
import json
from enum import Enum
from typing import Any, Mapping


# Used by: `ActionAsker`, `CodeStepContext`, `AnswerCheckerPrompt`, `FlowBuilder`, `StepBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/action_asker.py, session_runtime/application/runtime/steps/code/code_step_context.py,
# session_runtime/application/runtime/steps/runtime_prompts/answer_checker_prompt.py, session_runtime/application/selector/flow_builder.py,
# session_runtime/application/selector/step_builder.py
# Used for: The text a step tells a model (Q13-4 A, ADR-021): a text is sent as it is; anything else is the JSON of its plain data.
class ModelInputText:
    """The text a step tells a model (Q13-4 A, ADR-021): a text is sent as it is; anything else is the JSON of its plain data.

    The old code sent `str(dict)` of the domain classes, so the models read the Python `repr` of dataclasses (`UserGoal(summary=Summary(value=...))`,
    `<Domains.SYSTEM: 'system'>`): never designed, and different now that the objects changed. Here an object is written by its `to_dict()` (the shape the
    model is asked to write), an enum by its value, a list as a list; the keys keep the order the step gave them and the accents are kept. This is the ONE place
    that decides how what a step knows becomes what a model reads."""

    def of(self, content: Any) -> str:
        if isinstance(content, str):
            return content
        return json.dumps(
            self._plain(content),
            ensure_ascii=False,
        )

    def _plain(self, content: Any) -> Any:
        if content is None or isinstance(content, (str, int, float, bool)):
            return content
        if isinstance(content, Enum):
            return content.value
        if hasattr(content, "to_dict"):
            return self._plain(content.to_dict())
        if isinstance(content, Mapping):
            return {str(key): self._plain(entry) for key, entry in content.items()}
        if isinstance(content, (list, tuple, set, frozenset)):
            return [self._plain(entry) for entry in content]
        if dataclasses.is_dataclass(content) and not isinstance(content, type):
            return {field.name: self._plain(getattr(
                content,
                field.name,
            )) for field in dataclasses.fields(content)}
        raise TypeError(f"a {type(content).__name__} cannot be written for a model")
