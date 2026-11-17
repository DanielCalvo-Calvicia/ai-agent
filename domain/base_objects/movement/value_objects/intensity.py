from dataclasses import dataclass

from domain.base_objects._shared.errors.invalid_value import InvalidValue

MIN_INTENSITY = 1
MAX_INTENSITY = 5
DEFAULT_INTENSITY_VALUE = 3


@dataclass(frozen=True)
class Intensity:
    """How strong an emotion is: a whole number from 1 (barely there) to 5 (very strong), the enum of `schema/response/expression/intensity.schema.json`."""
    value: int = DEFAULT_INTENSITY_VALUE

    def __post_init__(self) -> None:
        if isinstance(self.value, bool) or not isinstance(self.value, int) or not (MIN_INTENSITY <= self.value <= MAX_INTENSITY):
            raise InvalidValue(f"The intensity must be a whole number from {MIN_INTENSITY} to {MAX_INTENSITY}, not {self.value!r}.")


DEFAULT_INTENSITY = Intensity()
