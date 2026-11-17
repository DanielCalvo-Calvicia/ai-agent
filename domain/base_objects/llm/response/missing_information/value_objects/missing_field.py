from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class MissingField(NonBlankText):
    """schema: missing_information[].field. The name of the piece of information that is missing: not blank."""
    label = "Field value"
