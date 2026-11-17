from dataclasses import dataclass
from typing import Any, List, Optional, Union

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.model_set.value_objects.fallback_list import FallbackList
from domain.base_objects.model_set.value_objects.model_set_name import ModelSetName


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
    def from_value(cls, value: Any) -> "ModelChoice":
        """From what a file writes: a text is the name of a model set, a list is the ordered model ids. Anything else (a table, a number) is refused."""
        if isinstance(value, str):
            return cls(set_name=ModelSetName(value))
        if isinstance(value, (list, tuple)):
            return cls(models=FallbackList.of(value))
        raise InvalidValue(f"must be a list of model ids or the name of a model set, not {value!r}")

    def to_value(self) -> Union[str, List[str]]:
        return self.set_name.value if self.set_name is not None else self.models.ids()
