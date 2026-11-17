from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class WhyNeeded(NonBlankText):
    """schema: missing_information[].why_needed. How the missing piece affects the execution: not blank."""
    label = "Why needed value"
