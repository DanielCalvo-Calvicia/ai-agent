import dataclasses
from enum import Enum
from typing import Any, Dict, Mapping

from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState


# Used by: `StepAttempts`; the tests also use it.
# Path: session_runtime/application/runtime/flow/step_attempts.py
# Used for: The state of a flow as plain, JSON-ready data: one entry per field, each domain object written by its `to_dict()`, each enum by its value (the shape
# a model is told, see `ModelInputText`).
def plain_state(state: FlowState) -> Dict[str, Any]:
    """The state of a flow as plain, JSON-ready data: one entry per field, each domain object written by its `to_dict()`, each enum by its value (the shape a model is told, see
    `ModelInputText`). A thing that cannot be written is its `repr`: the trace shows it and never fails. Built only when the trace is active."""
    fields_view: Dict[str, Any] = {}
    for state_field in dataclasses.fields(state):
        fields_view[state_field.name] = plain_content(getattr(state, state_field.name))
    return fields_view


# Used by: `plain_state()`; the tests also use it.
# Path: session_runtime/application/runtime/trace/helpers/plain_state.py
# Used for: Any piece of the state as plain data (see `plain_state`).
def plain_content(content: Any) -> Any:
    """Any piece of the state as plain data (see `plain_state`)."""
    if content is None or isinstance(content, (str, int, float, bool)):
        return content
    if isinstance(content, Enum):
        return content.value
    if hasattr(content, "to_dict"):
        return plain_content(content.to_dict())
    if isinstance(content, Mapping):
        plain_mapping = {}
        for key, entry in content.items():
            plain_mapping[str(key)] = plain_content(entry)
        return plain_mapping
    if isinstance(content, (list, tuple, set, frozenset)):
        plain_list = []
        for entry in content:
            plain_list.append(plain_content(entry))
        return plain_list
    if dataclasses.is_dataclass(content) and not isinstance(content, type):
        plain_fields = {}
        for content_field in dataclasses.fields(content):
            plain_fields[content_field.name] = plain_content(getattr(content, content_field.name))
        return plain_fields
    return repr(content)
