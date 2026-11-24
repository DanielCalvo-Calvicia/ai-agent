from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `Step`; the tests also use it.
# Path: engine/domain/base_objects/step/step.py
# Used for: The family a step belongs to (`group` of its declaration): the flow it was written for, or `common` for what two flows share.
class StepGroup(ValueEnum):
    """The family a step belongs to (`group` of its declaration): the flow it was written for, or `common` for what two flows share.

    `rank` is the order the tables list the groups in, and the text groups (rank 0) are the ones the cost and budget tables cover.
    """
    IDENTIFICATION = "identification"
    COMMON = "common"
    SPECIAL = "special"
    MOVEMENT = "movement"
    EXPRESSION = "expression"
    FAST = "fast"

    @property
    def rank(self) -> int:
        return {"movement": 1, "expression": 2, "fast": 3}.get(self.value, 0)

    @property
    def is_text(self) -> bool:
        return self.rank == 0
