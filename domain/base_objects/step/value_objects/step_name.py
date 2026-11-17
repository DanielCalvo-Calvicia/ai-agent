from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class StepName(NonBlankText):
    """The name of a step: the name of its `step_defs/<name>.json`, the one the flows, the profiles, the metrics and the model sets use. Not blank."""
    label = "Step name"
