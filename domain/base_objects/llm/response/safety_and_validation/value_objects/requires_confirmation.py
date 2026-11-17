from domain.base_objects._shared.value_objects.flag import Flag


class RequiresConfirmation(Flag):
    """schema: safety_and_validation.requires_confirmation. True when the user must agree explicitly before the plan runs."""
    label = "Requires confirmation"
