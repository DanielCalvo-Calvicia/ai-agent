from domain.base_objects._shared.errors.domain_error import DomainError


class SessionNotFound(DomainError, KeyError):
    """No started session has that id (the service was restarted, or the id is wrong). The API answers `SESSION_NOT_FOUND`: the client starts a new
    session and retries the message once. Any other error is a real failure."""

    def __init__(self, session_id: str) -> None:
        super().__init__(session_id)
        self.session_id = session_id

    def __str__(self) -> str:
        return f"session {self.session_id!r} not found"
