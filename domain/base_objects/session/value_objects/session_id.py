from domain.base_objects._shared.value_objects.non_blank_text import NonBlankText


class SessionId(NonBlankText):
    """The id of a started session, as the client holds it. Making one (a random id) is the application's; here it is only a text that is not blank."""
    label = "Session id"
