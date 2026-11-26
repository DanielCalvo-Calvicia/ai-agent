import hashlib
import hmac
from typing import Optional

from engine.domain.base_objects._shared.value_objects.sha256_hex import Sha256Hex

NO_HASH = "0" * 64        # the placeholder a profile holds before its token is set, and what an unknown profile is compared with (no token has this hash)


# Used by: `Profile`, `decide_access()`; the tests also use it.
# Path: engine/domain/base_objects/profile/profile.py, session_runtime/domain/base_objects/session_objects/profile_access/helpers/decide_access.py
# Used for: The SHA-256 of the token a client must send to use a profile (`token_sha256` of the file).
class TokenHash(Sha256Hex):
    """The SHA-256 of the token a client must send to use a profile (`token_sha256` of the file). The token itself is never stored.

    The token is a check against a mistake, not access control (Q08-8): anyone who knows it can use the profile.
    """
    label = "The token hash"

    @property
    def is_placeholder(self) -> bool:
        """True for the 64 zeros a new profile starts with: nobody can use a profile until a real hash replaces it."""
        return self.value == NO_HASH

    @classmethod
    def of_token(cls, token: str) -> "TokenHash":
        """The hash of the token a client sent (SHA-256, in hex)."""
        return cls(hashlib.sha256(token.encode("utf-8")).hexdigest())

    def matches(self, token: Optional[str]) -> bool:
        """Whether `token` is the token this hash was made from.

        The comparison is constant-time and always happens, even when there is no token, so refusing one takes as long as refusing another. A placeholder
        hash (64 zeros) matches nobody, not even the empty token.
        """
        if isinstance(token, str) and token:
            given = TokenHash.of_token(token).value
        else:
            given = NO_HASH
        matches = hmac.compare_digest(given, self.value)
        return matches and not self.is_placeholder
