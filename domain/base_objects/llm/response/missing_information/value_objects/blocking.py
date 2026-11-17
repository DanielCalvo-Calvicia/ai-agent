from domain.base_objects._shared.value_objects.flag import Flag


class Blocking(Flag):
    """schema: missing_information[].blocking. True when the plan cannot go on until the user gives the piece."""
    label = "Blocking value"
