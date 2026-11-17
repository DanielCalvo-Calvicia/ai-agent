from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class BlockingReason(NonBlankText):
    """schema: next_step.blocking_reason. Why the run cannot go on when it is not ready to execute: not blank."""
    label = "Blocking reason"
