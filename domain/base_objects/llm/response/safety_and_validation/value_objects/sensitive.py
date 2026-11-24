from engine.domain.base_objects._shared.value_objects.flag import Flag


# Used by: `SafetyAndValidation`; the tests also use it.
# Path: domain/base_objects/llm/response/safety_and_validation/safety_and_validation.py
# Used for: the field `safety_and_validation.sensitive` of the answer schema the models write.
class Sensitive(Flag):
    """schema: safety_and_validation.sensitive. True when the request involves sensitive or restricted content."""
    label = "Sensitive"
