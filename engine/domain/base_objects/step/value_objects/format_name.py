from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `Step`; the tests also use it.
# Path: engine/domain/base_objects/step/step.py
# Used for: The name of the format of a step's answer (`format_name`): the name the provider shows for the schema, and the one the scripted tests key on.
class FormatName(NonBlankText):
    """The name of the format of a step's answer (`format_name`): the name the provider shows for the schema, and the one the scripted tests key on. Not blank."""
    label = "format_name"
