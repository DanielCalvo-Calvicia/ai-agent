import re

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText

DEFAULT_PACK = "default"        # the one pack that lives in this project, is always loaded from there and is never a package (ADR-025)

_PACK_NAME = re.compile(r"[a-z0-9][a-z0-9_]*")


# Used by: `Pack`, `ProfileName`, `PackConfigSource`, `skeleton_of()`, `Selection`; the tests also use it.
# Path: engine/domain/base_objects/pack/pack.py, engine/domain/base_objects/profile/value_objects/profile_name.py,
# engine/infrastructure/outbound/config/pack_config_source.py, scripts/make_pack_package.py,
# session_runtime/domain/base_objects/session_objects/session/value_objects/selection.py
# Used for: The name of a pack, the folder of `packs/` it lives in: lower-case letters, digits and `_`, starting with a letter or a digit.
class PackName(NonBlankText):
    """The name of a pack, the folder of `packs/` it lives in: lower-case letters, digits and `_`, starting with a letter or a digit.

    The `-` is not allowed: it is the separator of a profile's public name (`<pack>-<profile>`), which is split at the first one.
    """
    label = "Pack name"

    def __post_init__(self) -> None:
        super().__post_init__()
        if not _PACK_NAME.fullmatch(self.value):
            raise InvalidValue(f"Pack name {self.value!r} must use lower-case letters, digits and `_`, and start with a letter or a digit.")

    @property
    def is_default(self) -> bool:
        return self.value == DEFAULT_PACK
