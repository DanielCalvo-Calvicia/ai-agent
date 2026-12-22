from dataclasses import dataclass
from typing import ClassVar, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `RequiredEnv`, `Dependencies`, `RequiredInputs`, `RequiredServers`, `RequestedUserInput`.
# Path: engine/domain/base_objects/pack/value_objects/required_env.py,
# session_runtime/domain/base_objects/default_response/action/value_objects/dependencies.py,
# session_runtime/domain/base_objects/default_response/action/value_objects/required_inputs.py,
# session_runtime/domain/base_objects/default_response/mcp_routing/value_objects/required_servers.py,
# session_runtime/domain/base_objects/default_response/next_step/value_objects/requested_user_input.py
# Used for: The base of the value objects that are a list of texts (`Dependencies`, `RequiredInputs`, `RequiredServers`...).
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
        for text_item in self.values:
            if not isinstance(text_item, str) or not text_item.strip():
                raise InvalidValue(f"{self.label} cannot hold an empty or not text item: {list(self.values)!r}.")
        if len(self.values) < self.min_items:
            raise InvalidValue(f"{self.label} needs at least {self.min_items} item(s).")
        object.__setattr__(
            self,
            "values",
            tuple(self.values),
        )

    def with_item(self, new_text: str, unique: bool = False) -> "TextList":
        """A new list with `new_text` at the end. With `unique`, an item already in the list is refused."""
        if not isinstance(new_text, str) or not new_text.strip():
            raise InvalidValue(f"{self.label} cannot hold an empty item.")
        if unique and new_text in self.values:
            raise InvalidValue(f"{self.label} already has {new_text!r}.")
        return type(self)(self.values + (new_text,))

    def __len__(self) -> int:
        return len(self.values)
