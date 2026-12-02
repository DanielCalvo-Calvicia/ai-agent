import re

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText

DEFAULT_PROFILE = "default"        # the profile a request with no `profile` runs: the only one that needs no token

_PROFILE_NAME = re.compile(r"[a-z0-9][a-z0-9_-]*")


# Used by: `Profile`, `resolve_waiting_question()`, `ProfileGate`, `decide_access()`, `Session`, `Pause`; the tests also use it.
# Path: engine/domain/base_objects/profile/profile.py, session_runtime/application/runtime/flow/helpers/resolve_waiting_question.py,
# session_runtime/application/selector/profile_gate.py, session_runtime/domain/base_objects/session_objects/profile_access/helpers/decide_access.py,
# session_runtime/domain/base_objects/session_objects/session/session.py, session_runtime/domain/base_objects/session_objects/session/value_objects/pause.py
# Used for: The public name of a profile, what a client sends in `profile` and the name of its file: lower-case letters, digits, `_` and `-`, starting with a
# letter or a digit.
class ProfileName(NonBlankText):
    """The public name of a profile, what a client sends in `profile` and the name of its file: lower-case letters, digits, `_` and `-`, starting with a letter or a digit.

    It is not an enum: a profile is a file, and a new file is a new profile.
    """
    label = "Profile name"

    def __post_init__(self) -> None:
        super().__post_init__()
        if not _PROFILE_NAME.fullmatch(self.value):
            raise InvalidValue(f"Profile name {self.value!r} must use lower-case letters, digits, `_` and `-`, and start with a letter or a digit.")

    @property
    def is_default(self) -> bool:
        return self.value == DEFAULT_PROFILE
