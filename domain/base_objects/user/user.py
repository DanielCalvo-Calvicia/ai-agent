from dataclasses import dataclass
from typing import Optional

from domain.base_objects.user.value_objects.email import Email
from domain.base_objects.user.value_objects.username import Username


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
        return cls(Username(username), Email(email) if email and email.strip() else None)
