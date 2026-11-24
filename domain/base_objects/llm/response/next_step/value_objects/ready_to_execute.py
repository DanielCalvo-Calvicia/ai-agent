from engine.domain.base_objects._shared.value_objects.flag import Flag


# Used by: `NextStep`; the tests also use it.
# Path: domain/base_objects/llm/response/next_step/next_step.py
# Used for: the field `next_step.ready_to_execute` of the answer schema the models write.
class ReadyToExecute(Flag):
    """schema: next_step.ready_to_execute. True when the actions may run now, with nothing more from outside."""
    label = "Ready to execute"
