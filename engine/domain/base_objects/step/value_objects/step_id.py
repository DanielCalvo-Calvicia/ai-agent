from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `Step`; the tests also use it.
# Path: engine/domain/base_objects/step/step.py
# Used for: The number of a step (`legacy_id` of its declaration, the old phase number): a label that stays next to the name in failures and metrics.
@dataclass(frozen=True)
class StepId:
    """The number of a step (`legacy_id` of its declaration, the old phase number): a label that stays next to the name in failures and metrics.
    A whole number of one or more. That two steps do not share one is a rule over all the steps (operations/assembly)."""
    value: int

    def __post_init__(self) -> None:
        if isinstance(self.value, bool) or not isinstance(self.value, int) or self.value < 1:
            raise InvalidValue(f"legacy_id must be a whole number of one or more (the old phase number, a label), not {self.value!r}")
