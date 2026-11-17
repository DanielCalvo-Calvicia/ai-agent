import hashlib
import hmac
from typing import Optional

from domain.base_objects.profile.value_objects.token_hash import NO_HASH, TokenHash


def hash_token(token: str) -> str:
    """The SHA-256, in hex, of the token a client sent."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def token_matches(expected: Optional[TokenHash], token: Optional[str]) -> bool:
    """Whether `token` is the token whose hash a profile holds.

    The comparison is constant-time and always happens, even when there is nothing to match (an unknown profile, no token), so refusing one takes as
    long as refusing another. A placeholder hash (64 zeros) matches nobody, not even the empty token.
    """
    expected_hex = expected.value if expected is not None else NO_HASH
    given = hash_token(token) if isinstance(token, str) and token else NO_HASH
    matches = hmac.compare_digest(given, expected_hex)
    return matches and expected_hex != NO_HASH
