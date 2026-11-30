from engine.domain.base_objects._shared.value_objects.flag import Flag


# Used by: `MissingInformation`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/missing_information/missing_information.py
# Used for: the field `missing_information[].blocking` of the answer schema the models write.
class Blocking(Flag):
    """schema: missing_information[].blocking. True when the plan cannot go on until the user gives the piece."""
    label = "Blocking value"
