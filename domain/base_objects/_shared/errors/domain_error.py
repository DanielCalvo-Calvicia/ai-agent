class DomainError(Exception):
    """The base of every exception the domain raises. Catch it to catch them all; the subclasses say what went wrong."""
