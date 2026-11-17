from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class StateField(NonBlankText):
    """The NAME of a field of the state a flow carries (`message`, `actions`, `next_step`...): what a step reads and writes.

    That the name is one of the closed catalog (`config/state_fields.json`) is a rule over steps and the state together (operations/assembly);
    a test keeps the catalog equal to the fields of the state classes.
    """
    label = "State field"
