from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `MissingInformation`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/missing_information/missing_information.py
# Used for: the field `missing_information[].why_needed` of the answer schema the models write.
class WhyNeeded(NonBlankText):
    """schema: missing_information[].why_needed. How the missing piece affects the execution: not blank."""
    label = "Why needed value"
