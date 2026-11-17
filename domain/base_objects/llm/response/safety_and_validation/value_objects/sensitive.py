from domain.base_objects._shared.value_objects.flag import Flag


class Sensitive(Flag):
    """schema: safety_and_validation.sensitive. True when the request involves sensitive or restricted content."""
    label = "Sensitive"
