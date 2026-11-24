from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


# Used by: `Flow`, `Profile`; the tests also use it.
# Path: engine/domain/base_objects/flow/flow.py, engine/domain/base_objects/profile/profile.py
# Used for: The name of a flow: the name of its `flows/<name>.json` and the `flow` field of an answer (`identification`, `conversation`, `special`, `movement`,
# `expression`, `fast` today).
class FlowName(NonBlankText):
    """The name of a flow: the name of its `flows/<name>.json` and the `flow` field of an answer (`identification`, `conversation`, `special`, `movement`, `expression`, `fast`
    today). A flow is a file, so a new name is a new file, not a change of the domain: it is not an enum."""
    label = "Flow name"
