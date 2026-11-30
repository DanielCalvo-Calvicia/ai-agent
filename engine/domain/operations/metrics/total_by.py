from typing import Dict, Iterable, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord
from engine.domain.base_objects.llm._shared.value_objects.token_count import TokenCount

# The keys a record can be totalled by; `step` is the name of the step (the `phase_name` of the record).
RECORD_KEYS = ("profile", "flow", "step", "model", "client")


def _label(record: RequestRecord, keys: Tuple[str, ...]) -> Tuple[str, ...]:
    return tuple(record.phase_name if key == "step" else getattr(record, key) for key in keys)


def _check_keys(keys: Tuple[str, ...]) -> None:
    for key in keys:
        if key not in RECORD_KEYS:
            raise InvalidValue(f"cannot total by {key!r}. Keys: {', '.join(RECORD_KEYS)}")


def total_by(records: Iterable[RequestRecord], *keys: str) -> Dict[Tuple[str, ...], TokenCount]:
    """The tokens of the records grouped by any of RECORD_KEYS (`total_by(records, "profile", "model")`)."""
    _check_keys(keys)
    groups: Dict[Tuple[str, ...], TokenCount] = {}
    for record in records:
        groups.setdefault(
            _label(record, keys),
            TokenCount(),
        ).add(
            record.prompt_tokens,
            record.completion_tokens,
            record.total_tokens,
        )
    return groups


def duration_by(records: Iterable[RequestRecord], *keys: str) -> Dict[Tuple[str, ...], int]:
    """The milliseconds the calls took, grouped by any of RECORD_KEYS (`duration_by(records, "step")`); a call nobody timed adds 0."""
    _check_keys(keys)
    groups: Dict[Tuple[str, ...], int] = {}
    for record in records:
        label = _label(record, keys)
        groups[label] = groups.get(label, 0) + (record.duration_ms or 0)
    return groups
