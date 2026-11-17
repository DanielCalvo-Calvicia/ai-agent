from domain.base_objects._shared.value_objects.flag import Flag


class ReadyToExecute(Flag):
    """schema: next_step.ready_to_execute. True when the actions may run now, with nothing more from outside."""
    label = "Ready to execute"
