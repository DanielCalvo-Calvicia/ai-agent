from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class DefaultReturn(ValueEnum):
    """What the answer of a profile carries when the request does not say `return`: only the text to say (`text`, the default), or the whole
    `Response` of the run, with its classification and actions (`full`). A `return` in the request overrides it."""
    TEXT = "text"
    FULL = "full"
