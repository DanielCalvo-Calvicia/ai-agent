from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class FunctionName(NonBlankText):
    """The NAME of a function the runtime provides: a code step's own function (`function`) or one of the slots of an LLM step (`functions`).

    Which names exist is the application's (its table of functions); the domain keeps the name.
    """
    label = "Function name"
