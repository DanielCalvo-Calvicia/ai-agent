from dataclasses import dataclass
from typing import Any, List, Optional, Union

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.model_set.value_objects.fallback_list import FallbackList
from engine.domain.base_objects.model_set.value_objects.model_set_name import ModelSetName


# Used by: `Flow`, `Profile`, `FlowOverride`, `StepOverride`, `check_profile_references()`, `_levels()`; the tests also use it.
# Path: engine/domain/base_objects/flow/flow.py, engine/domain/base_objects/profile/profile.py,
# engine/domain/base_objects/profile/value_objects/flow_override.py, engine/domain/base_objects/profile/value_objects/step_override.py,
# engine/domain/operations/assembly/check_profile_references.py, session_runtime/domain/operations/models/resolve_models.py
# Used for: What one level of a profile or a flow says about models (its `models`): an ordered list of model ids, or the name of a model set.
@dataclass(frozen=True)
class ModelChoice:
    """What one level of a profile or a flow says about models (its `models`): an ordered list of model ids, or the name of a model set.

    One or the other, never both. That the set exists, and which step each level applies to, is for the code that resolves the models of a
    step (operations/models); this only says what the level wrote.
    """
    models: Optional[FallbackList] = None
    set_name: Optional[ModelSetName] = None

    def __post_init__(self) -> None:
        if (self.models is None) == (self.set_name is None):
            raise InvalidValue("A model choice is a list of model ids or the name of a model set, not both and not neither.")

    @classmethod
    def from_value(cls, written: Any) -> "ModelChoice":
        """From what a file writes: a text is the name of a model set, a list is the ordered model ids. Anything else (a table, a number) is refused."""
        if isinstance(written, str):
            return cls(set_name=ModelSetName(written))
        if isinstance(written, (list, tuple)):
            return cls(models=FallbackList.of(written))
        raise InvalidValue(f"must be a list of model ids or the name of a model set, not {written!r}")

    def to_value(self) -> Union[str, List[str]]:
        if self.set_name is not None:
            return self.set_name.value
        return self.models.ids()
