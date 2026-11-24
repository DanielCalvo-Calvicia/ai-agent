from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `Flow`, `StepRef`, `Profile`, `FlowOverride`, `Step`; the tests also use it.
# Path: engine/domain/base_objects/flow/flow.py, engine/domain/base_objects/flow/value_objects/step_ref.py, engine/domain/base_objects/profile/profile.py,
# engine/domain/base_objects/profile/value_objects/flow_override.py, engine/domain/base_objects/step/step.py
# Used for: The name of a step: the name of its `step_defs/<name>.json`, the one the flows, the profiles, the metrics and the model sets use.
class StepName(NonBlankText):
    """The name of a step: the name of its `step_defs/<name>.json`, the one the flows, the profiles, the metrics and the model sets use. Not blank."""
    label = "Step name"
