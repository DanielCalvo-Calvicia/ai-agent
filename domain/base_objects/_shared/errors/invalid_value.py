from domain.base_objects._shared.errors.domain_error import DomainError


class InvalidValue(DomainError, ValueError):
    """A value object was given a value it does not accept. The message says which value and why.

    It is a ValueError too, so a caller that catches ValueError (as the code did before the domain was rewritten) still works.
    """
