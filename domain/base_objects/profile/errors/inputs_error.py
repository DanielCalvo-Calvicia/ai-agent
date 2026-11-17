from domain.base_objects._shared.errors.domain_error import DomainError

MISSING_INPUT = "MISSING_INPUT"        # a required input did not come with the request
INVALID_INPUT = "INVALID_INPUT"        # an input is not one the profile takes, or is not valid


class InputsError(DomainError, ValueError):
    """The `inputs` of a request are missing or invalid. `code` is what the API answers (`MISSING_INPUT` or `INVALID_INPUT`); the message never holds the
    value the client sent."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
