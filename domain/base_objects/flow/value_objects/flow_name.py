from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class FlowName(NonBlankText):
    """The name of a flow: the name of its `flows/<name>.json` and the `flow` field of an answer (`identification`, `conversation`, `special`, `movement`, `expression`, `fast`
    today). A flow is a file, so a new name is a new file, not a change of the domain: it is not an enum."""
    label = "Flow name"
