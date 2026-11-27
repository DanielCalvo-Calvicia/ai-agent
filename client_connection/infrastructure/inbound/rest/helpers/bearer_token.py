"""Checks the `Authorization: Bearer` header of an admin call against the token, in constant time."""
import hmac


def is_authorized(authorization_header: str, expected_token: bytes) -> bool:
    """True when the header is `Bearer <token>` and the token is the expected one. The comparison takes the same time whatever the token given; the token is never logged."""
    scheme, _, given_token = (authorization_header or "").partition(" ")
    if scheme.lower() != "bearer" or not given_token:
        return False
    return hmac.compare_digest(
        given_token.strip().encode("utf-8"),
        expected_token,
    )
