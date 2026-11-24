from engine.domain.base_objects._shared.errors.domain_error import DomainError


# Used by: `ProfileGate`, `StateInputs`, `SessionService`, `ConfigLoader`, `Flag`, `NonBlankText`, `Sha256Hex`, `TextList`, `ValueEnum`, `AgentConfiguration`
# and 71 more; the tests also use it.
# Path: session_runtime/application/selector/profile_gate.py, session_runtime/application/selector/state_inputs.py, session_runtime/application/runtime/session/session_service.py,
# engine/application/services/files/config_loader.py, engine/domain/base_objects/_shared/value_objects/flag.py, engine/domain/base_objects/_shared/value_objects/non_blank_text.py,
# engine/domain/base_objects/_shared/value_objects/sha256_hex.py, engine/domain/base_objects/_shared/value_objects/text_list.py and 70 more files
# Used for: A value object was given a value it does not accept.
class InvalidValue(DomainError, ValueError):
    """A value object was given a value it does not accept. The message says which value and why.

    It is a ValueError too, so a caller that catches ValueError (as the code did before the domain was rewritten) still works.
    """
