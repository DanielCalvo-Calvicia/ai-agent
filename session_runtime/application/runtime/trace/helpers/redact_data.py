import re
from typing import Any, Sequence

REDACTED = "[redacted]"
SECRET_KEY = re.compile(
    r"(token|secret|password|authorization|bearer|cookie|api[_\-]?key)$",
    re.IGNORECASE,
)
SHORTEST_SECRET_VALUE = 4          # a shorter value (`1`, `on`) is not a secret and would damage ordinary text


# Used by: `RedactingMessageTrace`; the tests also use it.
# Path: session_runtime/application/runtime/trace/redacting_message_trace.py
# Used for: The data of an event with every secret taken out before anything is kept: a value under a key that ends like `token`, `secret`, `password`,
# `authorization`, `bearer`, `cookie` or `api_key` becomes `[redacted]`, and every text has ...
def redact_data(event_data: Any, secret_values: Sequence[str]) -> Any:
    """The data of an event with every secret taken out before anything is kept: a value under a key that ends like `token`, `secret`, `password`, `authorization`, `bearer`, `cookie` or
    `api_key` becomes `[redacted]`, and every text has the secret values it contains (the admin token, the values of the variables named like a key or an address) replaced.
    Counters such as `total_tokens` are not touched. The user's words and the tool answers are kept: that is what the trace is for."""
    if isinstance(event_data, dict):
        redacted_mapping = {}
        for key, field_content in event_data.items():
            if SECRET_KEY.search(str(key)):
                redacted_mapping[key] = REDACTED
            else:
                redacted_mapping[key] = redact_data(field_content, secret_values)
        return redacted_mapping
    if isinstance(event_data, (list, tuple)):
        redacted_items = []
        for list_element in event_data:
            redacted_items.append(redact_data(list_element, secret_values))
        return redacted_items
    if isinstance(event_data, str):
        return _redact_text(event_data, secret_values)
    return event_data


# Used by: `redact_data()`.
# Path: session_runtime/application/runtime/trace/helpers/redact_data.py
# Used for: The text with every secret value it contains replaced.
def _redact_text(text: str, secret_values: Sequence[str]) -> str:
    """The text with every secret value it contains replaced."""
    redacted_text = text
    for secret_value in secret_values:
        if len(secret_value) >= SHORTEST_SECRET_VALUE:
            redacted_text = redacted_text.replace(secret_value, REDACTED)
    return redacted_text
