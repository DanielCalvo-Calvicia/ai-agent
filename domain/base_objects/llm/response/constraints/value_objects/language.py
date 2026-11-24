from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `Constraints`; the tests also use it.
# Path: domain/base_objects/llm/response/constraints/constraints.py
# Used for: the field `constraints.language` of the answer schema the models write.
class Language(NonBlankText):
    """schema: constraints.language. The language of the reply, as the model wrote it (free text, not blank): the schema does not list languages."""
    label = "Language"
