# Used by: `ConfigError`, `InvalidValue`, `UnknownProfile`, `InputsError`, `ProfileMismatch`, `SessionNotFound`; the tests also use it.
# Path: engine/domain/base_objects/_shared/errors/config_error.py, engine/domain/base_objects/_shared/errors/invalid_value.py,
# engine/domain/base_objects/agent_configuration/errors/unknown_profile.py, engine/domain/base_objects/profile/errors/inputs_error.py,
# engine/domain/base_objects/profile/errors/profile_mismatch.py, session_runtime/domain/base_objects/session_objects/session/errors/session_not_found.py
# Used for: The base of every exception the domain raises.
class DomainError(Exception):
    """The base of every exception the domain raises. Catch it to catch them all; the subclasses say what went wrong."""
