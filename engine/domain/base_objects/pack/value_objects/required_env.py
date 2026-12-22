import re
from typing import ClassVar

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects._shared.value_objects.text_list import TextList

_VARIABLE_NAME = re.compile(r"[A-Z][A-Z0-9_]*")


# Used by: `Pack`; the tests also use it.
# Path: engine/domain/base_objects/pack/pack.py
# Used for: The names of the environment variables a pack needs (`requires_env` of its `pack.json`), never their values.
class RequiredEnv(TextList):
    """The names of the environment variables a pack needs (`requires_env` of its `pack.json`), never their values.

    Each one is written like an environment variable (upper-case letters, digits and `_`) and none is listed twice. Whether a variable is set is
    checked at start-up by the application, not here.
    """
    label: ClassVar[str] = "Required environment variables"

    def __post_init__(self) -> None:
        super().__post_init__()
        for variable_name in self.values:
            if not _VARIABLE_NAME.fullmatch(variable_name):
                raise InvalidValue(f"{self.label} must be written like an environment variable (upper-case letters, digits and `_`), not {variable_name!r}.")
        if len(set(self.values)) != len(self.values):
            raise InvalidValue(f"{self.label} lists a name twice: {list(self.values)!r}.")
