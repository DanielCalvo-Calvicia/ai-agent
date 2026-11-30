from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `NextStep`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/next_step/next_step.py
# Used for: the field `next_step.blocking_reason` of the answer schema the models write.
class BlockingReason(NonBlankText):
    """schema: next_step.blocking_reason. Why the run cannot go on when it is not ready to execute: not blank."""
    label = "Blocking reason"
