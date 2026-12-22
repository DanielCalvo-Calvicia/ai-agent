import re

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText
from engine.domain.base_objects.pack.value_objects.local_profile_name import LocalProfileName
from engine.domain.base_objects.pack.value_objects.pack_name import PackName

DEFAULT_PROFILE = "default"        # the profile a request with no `profile` runs: the only one that needs no token

_PROFILE_NAME = re.compile(r"[a-z0-9][a-z0-9_-]*")


# Used by: `PackedAssembly`, `Profile`, `PackConfigSource`, `DashboardService`, `resolve_waiting_question()`, `ConfigurationSelector`, `ProfileGate`,
# `decide_access()`, `Session`, `Pause` and 1 more; the tests also use it.
# Path: engine/domain/base_objects/agent_configuration/value_objects/packed_assembly.py, engine/domain/base_objects/profile/profile.py,
# engine/infrastructure/outbound/config/pack_config_source.py, session_runtime/application/runtime/dashboard/dashboard_service.py,
# session_runtime/application/runtime/flow/helpers/resolve_waiting_question.py, session_runtime/application/selector/configuration_selector.py,
# session_runtime/application/selector/profile_gate.py, session_runtime/domain/base_objects/session_objects/profile_access/helpers/decide_access.py and 3 more
# files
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

    @classmethod
    def of_pack(cls, pack: PackName, local: LocalProfileName) -> "ProfileName":
        """The public name of the profile `local` of the pack `pack`: `<pack>-<profile>` (ADR-025)."""
        return cls(f"{pack.value}-{local.value}")

    @property
    def pack(self) -> PackName:
        """The pack of the public name `<pack>-<profile>`: what is before the first `-`."""
        pack_text, separator, _ = self.value.partition("-")
        if not separator:
            raise InvalidValue(f"Profile name {self.value!r} is not written <pack>-<profile>.")
        return PackName(pack_text)

    @property
    def local(self) -> LocalProfileName:
        """The profile inside its pack, from the public name `<pack>-<profile>`: what is after the first `-`."""
        _, separator, local_text = self.value.partition("-")
        if not separator:
            raise InvalidValue(f"Profile name {self.value!r} is not written <pack>-<profile>.")
        return LocalProfileName(local_text)
