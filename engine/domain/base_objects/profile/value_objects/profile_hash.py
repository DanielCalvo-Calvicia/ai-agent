from engine.domain.base_objects._shared.value_objects.sha256_hex import Sha256Hex


# Used by: `Profile`; the tests also use it.
# Path: engine/domain/base_objects/profile/profile.py
# Used for: The SHA-256 of what a profile is made of (its file without the token hash and the `tested` note, the flow it runs, the model set it names and the
# text of its prompt overrides).
class ProfileHash(Sha256Hex):
    """The SHA-256 of what a profile is made of (its file without the token hash and the `tested` note, the flow it runs, the model set it names and the
    text of its prompt overrides). A model, a step, a tool or a prompt that changes changes it; a token does not. `helpers/compute_profile_hash.py` makes it."""
    label = "The profile hash"
