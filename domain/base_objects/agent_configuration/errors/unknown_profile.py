from domain.base_objects._shared.errors.domain_error import DomainError


class UnknownProfile(DomainError, KeyError):
    """No profile of that name is configured, or it was disabled because of a problem. The HTTP layer answers INVALID_PROFILE, the same as for a wrong
    token, so a client cannot tell them apart."""

    def __init__(self, name: str) -> None:
        super().__init__(name)
        self.name = name

    def __str__(self) -> str:
        return f"unknown or disabled profile {self.name!r}"
