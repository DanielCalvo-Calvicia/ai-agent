from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText

DEFAULT_MODEL_SET = "proven"      # the set of the profiles that name none: every step on gemini-3.1-flash-lite with two fallbacks (ADR-012)


class ModelSetName(NonBlankText):
    """The name of a model set, as the file `model_sets/<name>.json` and a profile call it: not blank."""
    label = "Model set name"
