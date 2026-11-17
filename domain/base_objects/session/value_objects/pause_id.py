from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class PauseId(NonBlankText):
    """The id of a question the service is waiting an answer to: the answer must carry it back, so a late or foreign answer is not taken for the right one.
    Making one is the application's (a random id); here it is only a text that is not blank."""
    label = "Pause id"
