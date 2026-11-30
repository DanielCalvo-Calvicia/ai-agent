"""Refuses a call to a door of the session runtime that was not given the request object of its operation."""
from typing import Any, Type


def require_type(given: Any, expected_type: Type, message: str) -> None:
    """Refuses a call that was not given the request object of the operation it names: a `TypeError` with the message, before anything reaches the port."""
    if not isinstance(given, expected_type):
        raise TypeError(message)
