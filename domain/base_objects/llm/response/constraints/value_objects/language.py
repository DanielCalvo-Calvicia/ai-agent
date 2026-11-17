from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class Language(NonBlankText):
    """schema: constraints.language. The language of the reply, as the model wrote it (free text, not blank): the schema does not list languages."""
    label = "Language"
