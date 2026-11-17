from enum import Enum

from domain.base_objects._shared.errors.invalid_value import InvalidValue


class PrimaryIntent(str, Enum):
    """schema: intent.primary. What the user is mainly trying to do: the six values of the schema, no others."""
    INFORMATION_REQUEST = "information_request"
    TASK_EXECUTION = "task_execution"
    CONTENT_GENERATION = "content_generation"
    DECISION_SUPPORT = "decision_support"
    CLARIFICATION_REQUEST = "clarification_request"
    SYSTEM_OPERATION = "system_operation"

    @classmethod
    def of(cls, value: str) -> "PrimaryIntent":
        """The member whose value is `value`. InvalidValue, naming the valid ones, for anything else (an empty text included)."""
        try:
            return cls(value)
        except ValueError:
            valid = ", ".join(member.value for member in cls)
            raise InvalidValue(f"The primary intent {value!r} is not one of: {valid}.") from None
