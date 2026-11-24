from engine.domain.base_objects._shared.value_objects.flag import Flag


# Used by: `SafetyAndValidation`; the tests also use it.
# Path: domain/base_objects/llm/response/safety_and_validation/safety_and_validation.py
# Used for: the field `safety_and_validation.requires_confirmation` of the answer schema the models write.
class RequiresConfirmation(Flag):
    """schema: safety_and_validation.requires_confirmation. True when the user must agree explicitly before the plan runs."""
    label = "Requires confirmation"
