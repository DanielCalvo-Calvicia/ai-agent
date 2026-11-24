import re
from dataclasses import dataclass
from typing import ClassVar

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue

_SHA256_HEX = re.compile(r"[0-9a-f]{64}")


# Used by: `ProfileHash`, `TokenHash`; the tests also use it.
# Path: engine/domain/base_objects/profile/value_objects/profile_hash.py, engine/domain/base_objects/profile/value_objects/token_hash.py
# Used for: The base of the value objects that are a SHA-256 written in hex: exactly 64 characters, each one of `0-9a-f` (lower case).
@dataclass(frozen=True)
class Sha256Hex:
    """The base of the value objects that are a SHA-256 written in hex: exactly 64 characters, each one of `0-9a-f` (lower case).

    `TokenHash` (the hash of the token of a profile) and `ProfileHash` (the hash of what a profile is made of) are one-line subclasses that name
    themselves in `label`. The hash is only checked for its shape here; computing it is a rule of the object that owns it.
    """
    value: str
    label: ClassVar[str] = "The hash"

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not _SHA256_HEX.fullmatch(self.value):
            raise InvalidValue(f"{self.label} must be a SHA-256 in 64 lower-case hex characters.")
