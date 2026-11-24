from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText

DEFAULT_MODEL_SET = "proven"      # the set of the profiles that name none: every step on gemini-3.1-flash-lite with two fallbacks (ADR-012)


# Used by: `ModelSet`, `ModelChoice`; the tests also use it.
# Path: engine/domain/base_objects/model_set/model_set.py, engine/domain/base_objects/model_set/value_objects/model_choice.py
# Used for: The name of a model set, as the file `model_sets/<name>.json` and a profile call it: not blank.
class ModelSetName(NonBlankText):
    """The name of a model set, as the file `model_sets/<name>.json` and a profile call it: not blank."""
    label = "Model set name"
