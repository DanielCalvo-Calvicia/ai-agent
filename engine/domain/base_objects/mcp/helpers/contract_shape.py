import re

# The answer of a tool of the contract starts with `key: value` lines (a status, a count, a coverage...): it is already clean.
_CONTRACT_LINE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*:")


def has_contract_shape(text: str) -> bool:
    """Whether an answer already starts with the `key: value` lines of the tool contract, so no model has to clean it."""
    first = text.lstrip().split("\n", 1)[0]
    return bool(_CONTRACT_LINE.match(first))
