from enum import Enum

from domain.base_objects._shared.errors.invalid_value import InvalidValue


class ValueEnum(str, Enum):
    """The base of the enums that are the fixed values of a schema property (`status`, `tone`, `action_type`...).

    A member is a text, so it compares equal to its value (`NextStepStatus.RETRY == "retry"`). `of` is the way in from plain
    text: it gives the member or an InvalidValue that names the valid values, so an answer outside the schema says what was wrong.
    """

    @classmethod
    def of(cls, value):
        try:
            return cls(value)
        except (ValueError, TypeError):
            valid = ", ".join(member.value for member in cls)
            raise InvalidValue(f"The {cls.__name__} {value!r} is not one of: {valid}.") from None
