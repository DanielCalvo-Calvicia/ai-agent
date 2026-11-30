from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `ProfileGate`, `decide_access()`, `AccessDecision`; the tests also use it.
# Path: session_runtime/application/selector/profile_gate.py, session_runtime/domain/base_objects/session_objects/profile_access/helpers/decide_access.py,
# session_runtime/domain/base_objects/session_objects/profile_access/value_objects/access_decision.py
# Used for: Why a request was refused a profile.
class AccessReason(ValueEnum):
    """Why a request was refused a profile. For the LOG only: the client gets one generic answer (`INVALID_PROFILE`) whatever the reason, so it
    cannot tell an unknown profile from a wrong token. It never holds the token."""
    UNKNOWN_OR_DISABLED_PROFILE = "unknown_or_disabled_profile"
    NO_TOKEN = "no_token"
    WRONG_TOKEN = "wrong_token"
