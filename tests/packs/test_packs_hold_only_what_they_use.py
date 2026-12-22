"""T-15.15 (ADR-025): a pack holds only what it uses, except `default`, the base pack, which keeps every basic step and what is derived from them.

What a pack "uses" is what a profile of the pack reaches: its flow, the steps of that flow (and the steps a code step runs), the model sets and MCP servers it names, the prompts of
those steps and of the runtime (the generic rules, the capabilities, the answer checker), the schema trees its steps read, and the fields its steps and profiles declare. The files are
read as they are on disk, with no service started."""
import json
import pathlib

import pytest

PROJECT = pathlib.Path(__file__).resolve().parents[2]
PACKS = PROJECT / "packs"
PACKS_THAT_HOLD_ONLY_WHAT_THEY_USE = ["dynamics", "robot"]
STEPS_A_CODE_STEP_RUNS = {"action_executor": ["cognitive_worker", "mcp_operator", "data_engineer"]}
PROMPTS_OF_THE_RUNTIME = {
    "prompts/0_generic_prompt.txt",
    "prompts/capabilities.txt",
    "prompts/9_answer_checker.txt",
}
FIELDS_THE_REQUEST_SETS = {"speak_movements"}


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _definitions(pack, folder):
    definitions = {}
    for path in sorted((PACKS / pack / folder).glob("*.json")):
        definitions[path.stem] = _read(path)
    return definitions


def _strings(node, found):
    if isinstance(node, dict):
        for key, child in node.items():
            found.add(key)
            _strings(child, found)
    elif isinstance(node, list):
        for child in node:
            _strings(child, found)
    elif isinstance(node, str):
        found.add(node)


def _strings_of(document):
    found = set()
    _strings(document, found)
    return found


def _field_names(entries):
    names = set()
    for entry in entries or []:
        if isinstance(entry, str):
            names.add(entry.rstrip("?"))
        elif isinstance(entry, dict):
            for field_name in entry.values():
                names.add(str(field_name).rstrip("?"))
    return names


def _what_the_pack_uses(pack):
    profiles = _definitions(pack, "profiles")
    flows = _definitions(pack, "flows")
    steps = _definitions(pack, "step_defs")
    model_sets = _definitions(pack, "model_sets")
    servers = _definitions(pack, "mcps")
    used = {
        "flows": set(),
        "steps": set(),
        "model_sets": set(),
        "servers": set(),
        "prompts": set(PROMPTS_OF_THE_RUNTIME),
        "trees": set(),
        "fields": set(FIELDS_THE_REQUEST_SETS),
    }
    for profile in profiles.values():
        words = _strings_of(profile)
        if profile.get("flow"):
            used["flows"].add(profile["flow"])
        used["steps"] |= words & set(steps)
        used["model_sets"] |= words & set(model_sets)
        used["servers"] |= words & set(servers)
        used["prompts"] |= {word for word in words if word.endswith(".txt")}
        inputs = profile.get("inputs") or {}
        used["fields"] |= set(inputs.get("requires") or [])
        used["fields"] |= set(inputs.get("accepts") or [])
        used["fields"] |= set((profile.get("initial_state") or {}).keys())
    for flow_name in used["flows"]:
        words = _strings_of(flows[flow_name])
        used["steps"] |= words & set(steps)
        used["model_sets"] |= words & set(model_sets)
    for step_name in sorted(used["steps"]):
        used["steps"] |= set(STEPS_A_CODE_STEP_RUNS.get(step_name, []))
    for step_name in used["steps"]:
        step = steps[step_name]
        words = _strings_of(step)
        used["prompts"] |= {word for word in words if word.endswith(".txt")}
        for word in words:
            if word.endswith(".schema.json") and "/" in word:
                used["trees"].add(word.split("/")[0])
        used["fields"] |= _field_names(step.get("reads"))
        used["fields"] |= _field_names(step.get("writes"))
    return used


def _held(pack):
    prompts = set()
    for path in (PACKS / pack / "prompts").rglob("*.txt"):
        prompts.add(path.relative_to(PACKS / pack).as_posix())
    trees = set()
    for path in (PACKS / pack / "schema" / "response").iterdir():
        trees.add(path.name)
    catalog = _read(PACKS / pack / "config" / "state_fields.json")["fields"]
    always = {name for name, entry in catalog.items() if entry.get("always")}
    return {
        "flows": set(_definitions(pack, "flows")),
        "steps": set(_definitions(pack, "step_defs")),
        "model_sets": set(_definitions(pack, "model_sets")),
        "servers": set(_definitions(pack, "mcps")),
        "prompts": prompts,
        "trees": trees,
        "fields": set(catalog) - always,
    }


@pytest.mark.parametrize(
    "pack",
    PACKS_THAT_HOLD_ONLY_WHAT_THEY_USE,
)
@pytest.mark.parametrize(
    "kind",
    ["flows", "steps", "model_sets", "servers", "prompts", "trees", "fields"],
)
def test_the_pack_holds_nothing_that_no_profile_of_it_reaches(pack, kind):
    unused = _held(pack)[kind] - _what_the_pack_uses(pack)[kind]
    assert unused == set(), f"pack {pack} holds {sorted(unused)} that no profile of it uses"


def test_default_holds_every_step_a_profile_of_it_or_a_code_step_runs():
    used = _what_the_pack_uses("default")
    assert used["steps"] <= _held("default")["steps"]
