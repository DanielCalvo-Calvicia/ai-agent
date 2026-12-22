import re

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText

_LOCAL_PROFILE_NAME = re.compile(r"[a-z0-9][a-z0-9_]*")


# Used by: `Pack`, `ProfileName`, `PackConfigSource`, `Selection`; the tests also use it.
# Path: engine/domain/base_objects/pack/pack.py, engine/domain/base_objects/profile/value_objects/profile_name.py,
# engine/infrastructure/outbound/config/pack_config_source.py, session_runtime/domain/base_objects/session_objects/session/value_objects/selection.py
# Used for: The name of a profile inside its pack (`chat` in `default-chat`): lower-case letters, digits and `_`, starting with a letter or a digit.
class LocalProfileName(NonBlankText):
    """The name of a profile inside its pack (`chat` in `default-chat`): lower-case letters, digits and `_`, starting with a letter or a digit.

    It has no `-`, for the same reason a pack name has none: the public name is split at the first one.
    """
    label = "Local profile name"

    def __post_init__(self) -> None:
        super().__post_init__()
        if not _LOCAL_PROFILE_NAME.fullmatch(self.value):
            raise InvalidValue(f"Local profile name {self.value!r} must use lower-case letters, digits and `_`, and start with a letter or a digit.")
