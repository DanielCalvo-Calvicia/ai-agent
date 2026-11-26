from dataclasses import dataclass
from typing import Iterator, List, Sequence, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.value_objects.selected_model import SelectedModel, get_selected_model


# Used by: `ModelSet`, `ModelChoice`, `Step`, `StepCaller`, `AnswerCheckerPrompt`, `ModelChooser`, `resolve_models()`, `ClarificationPrompt`; the tests also use
# it.
# Path: engine/domain/base_objects/model_set/model_set.py, engine/domain/base_objects/model_set/value_objects/model_choice.py,
# engine/domain/base_objects/step/step.py, session_runtime/application/runtime/llm/step_caller.py,
# session_runtime/application/runtime/steps/runtime_prompts/answer_checker_prompt.py, session_runtime/domain/operations/models/model_chooser.py,
# session_runtime/domain/operations/models/resolve_models.py, session_runtime/domain/operations/prompting/clarification_prompt.py
# Used for: The models a step may use, in order: the first answers, the next ones replace it when it is out of capacity (ADR-014).
@dataclass(frozen=True)
class FallbackList:
    """The models a step may use, in order: the first answers, the next ones replace it when it is out of capacity (ADR-014).

    Never empty; every model is one of the catalog (`known_models`); a model is not listed twice, because the same model as its own
    fallback would repeat the failure.
    """
    models: Tuple[SelectedModel, ...]

    def __post_init__(self) -> None:
        if isinstance(self.models, (list, tuple)):
            models = tuple(self.models)
        else:
            models = ()
        if not models:
            raise InvalidValue("must be a list of model ids, the first one answers and the next ones are the fallback")
        if not all(isinstance(model, SelectedModel) for model in models):
            raise InvalidValue("a fallback list holds models of the catalog")
        if len({model.id for model in models}) != len(models):
            raise InvalidValue(f"a model is listed twice: {[model.id for model in models]}")
        object.__setattr__(self, "models", models)

    @classmethod
    def of(cls, ids: Sequence[str]) -> "FallbackList":
        """From a list of model ids as a file writes it. InvalidValue when it is not a list, is empty, or names a model the catalog does not have."""
        if not isinstance(ids, (list, tuple)) or not ids:
            raise InvalidValue("must be a list of model ids, the first one answers and the next ones are the fallback")
        models: List[SelectedModel] = []
        for model_id in ids:
            try:
                models.append(get_selected_model(str(model_id)))
            except (ValueError, TypeError):
                raise InvalidValue(f"{model_id!r} is not a model of the catalog (known_models)") from None
        return cls(tuple(models))

    @property
    def first(self) -> SelectedModel:
        """The model that answers."""
        return self.models[0]

    @property
    def fallbacks(self) -> Tuple[SelectedModel, ...]:
        """The models that replace the first one, in order."""
        return self.models[1:]

    def ids(self) -> List[str]:
        return [model.id for model in self.models]

    def __iter__(self) -> Iterator[SelectedModel]:
        return iter(self.models)

    def __len__(self) -> int:
        return len(self.models)
