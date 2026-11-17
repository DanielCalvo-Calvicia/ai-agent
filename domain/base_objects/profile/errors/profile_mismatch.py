from domain.base_objects._shared.errors.domain_error import DomainError


class ProfileMismatch(DomainError, ValueError):
    """The run waiting for the user belongs to another flow than the one of the profile asked (the API answers PROFILE_MISMATCH)."""
