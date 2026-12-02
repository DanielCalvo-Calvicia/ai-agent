from typing import Any, Dict, Mapping


# Used by: `StepAttempts`; the tests also use it.
# Path: session_runtime/application/runtime/flow/step_attempts.py
# Used for: What a step did to the state: the fields it `added` (empty before), `changed` (with what they were and what they are) and `removed` (with what they
# were), each by name.
def diff_state(before: Mapping[str, Any], after: Mapping[str, Any]) -> Dict[str, Any]:
    """What a step did to the state: the fields it `added` (empty before), `changed` (with what they were and what they are) and `removed` (with what they were), each by name.
    A field with the same plain value before and after is not in it."""
    added: Dict[str, Any] = {}
    changed: Dict[str, Any] = {}
    removed: Dict[str, Any] = {}
    for name in sorted(set(before) | set(after)):
        value_before = before.get(name)
        value_after = after.get(name)
        if value_before == value_after:
            continue
        if value_before is None:
            added[name] = value_after
        elif value_after is None:
            removed[name] = value_before
        else:
            changed[name] = {
                "before": value_before,
                "after": value_after,
            }
    return {
        "added": added,
        "changed": changed,
        "removed": removed,
    }
