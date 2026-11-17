from domain.base_objects._shared.value_objects.sha256_hex import Sha256Hex

NO_HASH = "0" * 64        # the placeholder a profile holds before its token is set, and what an unknown profile is compared with (no token has this hash)


class TokenHash(Sha256Hex):
    """The SHA-256 of the token a client must send to use a profile (`token_sha256` of the file). The token itself is never stored.

    The token is a check against a mistake, not access control (Q08-8): anyone who knows it can use the profile.
    """
    label = "The token hash"

    @property
    def is_placeholder(self) -> bool:
        """True for the 64 zeros a new profile starts with: nobody can use a profile until a real hash replaces it."""
        return self.value == NO_HASH
