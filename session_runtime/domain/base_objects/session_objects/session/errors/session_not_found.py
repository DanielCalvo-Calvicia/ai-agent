from engine.domain.base_objects._shared.errors.domain_error import DomainError


# Used by: no other production code; only the tests use it.
# Path: session_runtime/domain/base_objects/session_objects/session/errors/session_not_found.py (defined here, not used by another file)
# Used for: No started session has that id (the service was restarted, or the id is wrong).
class SessionNotFound(DomainError, KeyError):
    """No started session has that id (the service was restarted, or the id is wrong). The API answers `SESSION_NOT_FOUND`: the client starts a new
    session and retries the message once. Any other error is a real failure."""

    session_id: str

    def __init__(self, session_id: str) -> None:
        super().__init__(session_id)
        self.session_id = session_id

    def __str__(self) -> str:
        return f"session {self.session_id!r} not found"
