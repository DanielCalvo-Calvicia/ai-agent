from domain.base_objects._shared.errors.domain_error import DomainError


class ConfigError(DomainError, ValueError):
    """A file of the configuration cannot be used. The message names the file.

    It is a ValueError too, as it was in the code before the domain was rewritten, so a caller that catches ValueError still works.
    """
