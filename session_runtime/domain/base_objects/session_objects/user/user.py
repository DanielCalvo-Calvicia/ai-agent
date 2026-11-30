from dataclasses import dataclass
from typing import Optional

from session_runtime.domain.base_objects.session_objects.user.value_objects.email import Email
from session_runtime.domain.base_objects.session_objects.user.value_objects.username import Username


# Used by: `Session`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/session/session.py
# Used for: Who is talking to the robot: a username and, when the client gave one, an email address.
@dataclass(frozen=True)
class User:
    """Who is talking to the robot: a username and, when the client gave one, an email address.

    Personal data: no log line, metric or span holds a User, a Username or an Email.
    """
    username: Username
    email: Optional[Email] = None

    @classmethod
    def of(cls, username: str, email: Optional[str] = None) -> "User":
        """A user from the plain values a request carries. A blank email counts as no email."""
        return cls(
            Username(username),
            Email(email) if email and email.strip() else None,
        )
