from engine.domain.base_objects._shared.errors.domain_error import DomainError


# Used by: `Profile`; the tests also use it.
# Path: engine/domain/base_objects/profile/profile.py
# Used for: The run waiting for the user belongs to another flow than the one of the profile asked (the API answers PROFILE_MISMATCH).
class ProfileMismatch(DomainError, ValueError):
    """The run waiting for the user belongs to another flow than the one of the profile asked (the API answers PROFILE_MISMATCH)."""
