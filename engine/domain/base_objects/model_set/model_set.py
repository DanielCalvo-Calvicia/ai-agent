from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional

from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.model_set.value_objects.fallback_list import FallbackList
from engine.domain.base_objects.model_set.value_objects.model_set_name import ModelSetName

DEFAULT_KEY = "default"
_NOT_AN_ENTRY = (
    "schema_version",
    "name",
)      # keys of a model set file that are not a step; so are the ones that start with `_`


# Used by: `build_config_objects()`, `AgentConfiguration`, `ConfigObjects`, `check_profile_references()`, `check_step_names()`, `ModelChooser`,
# `resolve_models()`; the tests also use it.
# Path: engine/application/assembly/helpers/build_config_objects.py, engine/domain/base_objects/agent_configuration/agent_configuration.py,
# engine/domain/base_objects/agent_configuration/value_objects/config_objects.py, engine/domain/operations/assembly/check_profile_references.py,
# engine/domain/operations/assembly/check_step_names.py, session_runtime/domain/operations/models/model_chooser.py,
# session_runtime/domain/operations/models/resolve_models.py
# Used for: A named table of which models answer which step: `default` for the steps that say nothing, and one ordered list per step.
@dataclass(frozen=True)
class ModelSet:
    """A named table of which models answer which step: `default` for the steps that say nothing, and one ordered list per step.

    A list is the models a step may use, the first answers and the next ones are the fallback after a lack of capacity (ADR-014). The
    steps are kept by name as text: that a name is a step that exists is a rule over steps and model sets together (operations/assembly),
    because a model set cannot know the steps (it is a lower layer). A file of `model_sets/` is read with `from_dict`.
    """
    name: ModelSetName
    default: Optional[FallbackList] = None
    steps: Mapping[str, FallbackList] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.default is None and not self.steps:
            raise InvalidValue(f"A model set needs `{DEFAULT_KEY}` or at least one step.")
        if any(not isinstance(step, str) or not step.strip() for step in self.steps):
            raise InvalidValue("The steps of a model set are named by a text that is not blank.")
        object.__setattr__(
            self,
            "steps",
            dict(self.steps),
        )

    def models_for(self, step: str) -> Optional[FallbackList]:
        """The list of a step: its own entry, else `default`, else None (the level above decides)."""
        return self.steps.get(step) or self.default

    @classmethod
    def from_dict(cls, file_content: Mapping[str, Any], name: Optional[str] = None) -> "ModelSet":
        """A model set from the object of a file of `model_sets/`. `schema_version`, `name` and every key that starts with `_` (the comments)
        are not entries; every other key is a step, whose value is a list of model ids."""
        default = None
        steps: Dict[str, FallbackList] = {}
        for key, model_ids in file_content.items():
            if key.startswith("_") or key in _NOT_AN_ENTRY:
                continue
            try:
                models = FallbackList.of(model_ids)
            except InvalidValue as error:
                raise InvalidValue(f"{key}: {error}") from None
            if key == DEFAULT_KEY:
                default = models
            else:
                steps[key] = models
        return cls(
            ModelSetName(name if name is not None else file_content.get("name")),
            default,
            steps,
        )

    @classmethod
    def from_file(cls, name: str, file_content: Mapping[str, Any]) -> "ModelSet":
        """The model set of a file of `model_sets/`, or a ConfigError that names the file and says what is wrong with it: a list that is not
        a list or is empty, a model the catalog does not have, a model listed twice, a set with no entry.

        It cannot say that a key is not a step: the steps are above the model sets. Which names are steps is checked together with the
        profiles (operations/assembly).
        """
        try:
            return cls.from_dict(file_content, name)
        except InvalidValue as error:
            raise ConfigError(f"model_sets/{name}.json: {error}") from None

    def to_dict(self) -> Dict[str, Any]:
        """The entries as a file has them (without `schema_version`, `name` and the comments)."""
        entries: Dict[str, Any] = {}
        if self.default is not None:
            entries[DEFAULT_KEY] = self.default.ids()
        for step, models in self.steps.items():
            entries[step] = models.ids()
        return entries
