from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `Profile`, `InputNeeds`, `_fields()`, `Step`, `StepRead`; the tests also use it.
# Path: engine/domain/base_objects/profile/profile.py, engine/domain/base_objects/profile/value_objects/input_needs.py, engine/domain/base_objects/step/step.py,
# engine/domain/base_objects/step/value_objects/step_read.py
# Used for: The NAME of a field of the state a flow carries (`message`, `actions`, `next_step`...): what a step reads and writes.
class StateField(NonBlankText):
    """The NAME of a field of the state a flow carries (`message`, `actions`, `next_step`...): what a step reads and writes.

    That the name is one of the closed catalog (`config/state_fields.json`) is a rule over steps and the state together (operations/assembly);
    a test keeps the catalog equal to the fields of the state classes.
    """
    label = "State field"
