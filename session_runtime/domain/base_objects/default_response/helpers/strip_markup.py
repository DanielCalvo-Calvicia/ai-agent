import re

# A tag such as </parameter> or <invoke name="x">: markup a model sometimes leaks into its text (seen once on Claude).
# The reply is spoken aloud, so none of it may reach the user.
_STRAY_TAG = re.compile(r"</?[A-Za-z][\w:.-]*(?:\s[^<>]*)?/?>")


def strip_markup(text: str) -> str:
    """The text without stray tags, and without the blanks they leave."""
    if "<" not in text:
        return text
    return re.sub(
        r"[ \t]{2,}",
        " ",
        _STRAY_TAG.sub("", text),
    ).strip()
