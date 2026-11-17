from dataclasses import dataclass
from typing import ClassVar, Tuple

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class TextList:
    """The base of the value objects that are a list of texts (`Dependencies`, `RequiredInputs`, `RequiredServers`...).

    Immutable: the list is a tuple, and "adding" gives a new object. A text in it is never blank. A subclass names itself in `label` and
    says in `min_items` how many texts it needs (0 when it may be empty).
    """
    values: Tuple[str, ...] = ()
    label: ClassVar[str] = "The list"
    min_items: ClassVar[int] = 0

    def __post_init__(self) -> None:
        if isinstance(self.values, str) or not isinstance(self.values, (list, tuple)):
            raise InvalidValue(f"{self.label} must be a list of texts, not {self.values!r}.")
        if any(not isinstance(item, str) or not item.strip() for item in self.values):
            raise InvalidValue(f"{self.label} cannot hold an empty or not text item: {list(self.values)!r}.")
        if len(self.values) < self.min_items:
            raise InvalidValue(f"{self.label} needs at least {self.min_items} item(s).")
        object.__setattr__(self, "values", tuple(self.values))

    def with_item(self, item: str, unique: bool = False) -> "TextList":
        """A new list with `item` at the end. With `unique`, an item already in the list is refused."""
        if not isinstance(item, str) or not item.strip():
            raise InvalidValue(f"{self.label} cannot hold an empty item.")
        if unique and item in self.values:
            raise InvalidValue(f"{self.label} already has {item!r}.")
        return type(self)(self.values + (item,))

    def __len__(self) -> int:
        return len(self.values)
