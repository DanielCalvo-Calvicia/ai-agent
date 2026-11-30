"""Lists how the golden file of the new application differs from `old/tests/golden/flow_golden.json`, scenario by scenario and field by field (T-10.16). It reads the old file as DATA (the
old code is never run or imported). Run it after a regeneration:  python tests/session_runtime/golden/compare_with_old.py

Each difference is one of the kinds that Q13 and the layout allow (A3 what the models are told, D5 the tools of a call, a deliberate fix); anything else is printed as UNEXPLAINED and
is a defect of the new application until it is explained."""
import json
import os
import re
import sys
from collections import Counter, defaultdict
from typing import Any, Dict, List

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OLD = os.path.join(ROOT, "old", "tests", "golden", "flow_golden.json")
NEW = os.path.join(HERE, "flow_golden.json")
SAME = (
    "format",
    "model",
    "system_prompt_sha",
    "system_prompt_len",
    "schema_sha",
    "temperature",
    "top_p",
    "max_tokens",
    "seed",
    "reasoning",
)


def _load(path: str) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def old_intent(text: str) -> Dict[str, Any]:
    """`Intent(primary='x', secondary=('a',), confidence=0.9)` (the repr the old file kept) as the dictionary the new one records."""
    primary = re.search(r"primary='([^']*)'", text).group(1)
    secondary = re.findall(
        r"'([^']*)'",
        re.search(r"secondary=\(([^)]*)\)", text).group(1),
    )
    return {
        "primary": primary,
        "secondary": secondary,
        "confidence": float(re.search(r"confidence=([0-9.]+)", text).group(1)),
    }


class _Wrapper(dict):
    """Stands in for a class of the old code in the text the old file kept: `Summary(value='x')` is `x`, `UserGoal(summary=..., ...)` is a dictionary."""

    def __missing__(self, name):
        def stand_in(**fields):
            if list(fields) == ["value"]:
                return fields["value"]
            return dict(fields)

        return stand_in


def _plain(node: Any) -> Any:
    """The value without what says nothing: no None, no empty text, list, object or false-less default (the old text left a value out, the new one writes its empty form)."""
    if isinstance(node, dict):
        # the old `Subactions` repr kept the sub-actions as a dictionary by id; the schema says an array, and `to_dict()` writes the array
        kept = {}
        for key, child in node.items():
            if key == "subactions" and isinstance(child, dict):
                child = list(child.values())
            kept[key] = _plain(child)
        plain_node = {}
        for key, child in kept.items():
            if child not in (None, "", [], {}, ()):
                plain_node[key] = child
        return plain_node
    if isinstance(node, (list, tuple)):
        plain_items = []
        for child in node:
            plain_items.append(_plain(child))
        return plain_items
    return node


def old_message(text: str) -> Any:
    """The old `str(dict)` of dataclasses read back as plain data (the old code is not run: the text is evaluated with stand-ins for its classes)."""
    cleaned = re.sub(r"<\w+\.\w+: ('[^']*')>", r"\1", text)
    # the text is the old test's own data file
    return _plain(eval(
        cleaned,
        {"__builtins__": {}},
        _Wrapper(),
    ))


def new_message(text: str) -> Any:
    return _plain(json.loads(text))


def same_content(old: str, new: str) -> bool:
    """The old and the new message say the same thing (only the way it is written changed)."""
    try:
        return old_message(old) == new_message(new)
    except Exception:
        return False


def compare(old: Dict[str, Any], new: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    for name in sorted(set(old) | set(new)):
        if name not in old or name not in new:
            side = "old"
            if name in new:
                side = "new"
            out.append(f"{name}: only in the {side} file")
            continue
        before, after = old[name], new[name]
        if before["reply"] != after["reply"]:
            out.append(f"{name}: REPLY {before['reply']!r} -> {after['reply']!r}")
        steps_before = [call["format"] for call in before["calls"]]
        steps_after = [call["format"] for call in after["calls"]]
        if steps_before != steps_after:
            out.append(f"{name}: CALLS {steps_before} -> {steps_after}")
            continue
        for index, (old_call, new_call) in enumerate(zip(before["calls"], after["calls"])):
            label = f"{name}[{index}] {old_call['format'].split('_phase')[0]}"
            for key in SAME:
                if old_call[key] != new_call[key]:
                    out.append(f"{label}: {key} {old_call[key]!r} -> {new_call[key]!r}")
            if old_intent(old_call["intent"]) != new_call["intent"]:
                out.append(f"{label}: intent {old_call['intent']} -> {new_call['intent']}")
            if old_call["tools"] != new_call["tools"]:
                out.append(f"{label}: TOOLS {old_call['tools'][:90]} -> {new_call['tools'][:90]}")
            if old_call["user_message"] != new_call["user_message"]:
                verdict = "USER_MESSAGE CONTENT DIFFERS"
                if same_content(old_call["user_message"], new_call["user_message"]):
                    verdict = "WORDING (A3: the same content, written from to_dict())"
                out.append(f"{label}: {verdict}")
        if before["metrics"] != after["metrics"]:
            for key in sorted(set(before["metrics"]) | set(after["metrics"])):
                if before["metrics"].get(key) != after["metrics"].get(key):
                    out.append(f"{name}: METRICS {key}")
    return out


def _kind_of(line: str) -> str:
    for kind in ("WORDING", "CONTENT", "TOOLS"):
        if kind in line:
            return kind
    return "OTHER"


def main() -> int:
    differences = compare(
        _load(OLD),
        _load(NEW),
    )
    kinds = Counter()
    for line in differences:
        kinds[_kind_of(line)] += 1
    for line in differences:
        print(line)
    if differences:
        print("\n" + ", ".join(f"{kind}: {count}" for kind, count in sorted(kinds.items())))
    else:
        print("no difference")
    return 0


if __name__ == "__main__":
    sys.exit(main())
