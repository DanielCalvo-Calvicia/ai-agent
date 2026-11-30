from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `MissingInformation`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/missing_information/missing_information.py
# Used for: the field `missing_information[].field` of the answer schema the models write.
class MissingField(NonBlankText):
    """schema: missing_information[].field. The name of the piece of information that is missing: not blank."""
    label = "Field value"
