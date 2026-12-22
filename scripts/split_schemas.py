"""
Splits the full response schema into one file per node, recursively.

    python scripts/split_schemas.py           # check: lists what differs from disk (exit 1 if anything)
    python scripts/split_schemas.py --write   # write the tree, remove files that are not in it

`packs/<pack>/schema/response/<tree>/full.schema.json` (trees: `general`, `motion`, `expression`; a pack holds the ones its profiles use) is the one place a field is edited, in each pack
that has the tree (ADR-025: a pack is self-contained, so the copies are checked one by one; a pack may hold only the nodes its steps read, each equal to the same node of the full copy, T-15.15).
Everything else under that folder is generated from it, and `tests/test_schema_tree.py` fails when the two drift apart.

Layout (a node is a property, at any depth):
- a node with children (an object, or an array of objects) gets a folder named after it. Inside:
  its own file `<path>.schema.json` (the whole subtree, which is what the phases load), one file per child,
  and for an array its `<path>.item.schema.json` (the schema of one element).
- a node without children (string, number, boolean, free-form object, a `$ref`) is one file in its parent's folder.
- `<path>` is the dotted path of keys: `actions.mcp_context.server_id`.
- A file holds `{ "<last key>": <schema> }`. The `actions` file is the exception: it is the bare array schema
  with its `$defs`, because its elements refer to themselves (`subactions`) and the pipeline loads it that way.
- Folder names are the key, except `next_step` whose folder is `next_steps` (kept: phases point at it).
"""
import json
import os
import sys
from typing import Any, Dict, List

PROJECT_ROOT = os.path.abspath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..",
))
PACKS_DIR = os.path.join(
    PROJECT_ROOT,
    "packs",
)
# One tree per agent answer. `general` is the answer of the text flows (identification, conversation, special); `expression` is the
# emotion reader's (the gesture that goes with a reply); `motion` is the movement
# flow's own fields (its `next_step` is the general one, so it is not repeated there).
TREES = ("general", "motion", "expression")
FULL_FILE = "full.schema.json"
FOLDER_NAMES = {"next_step": "next_steps"}
# The action element is recursive (subactions), so it lives in the root `$defs` and elements point at it.
ACTION_DEF = "action"
ACTIONS_KEY = "actions"


def _is_container(schema: Dict[str, Any]) -> bool:
    return bool(_children(schema))


def _children(schema: Dict[str, Any]) -> Dict[str, Any]:
    """The child properties of a node: its own, or those of the elements when it is an array of objects."""
    element = _element(schema)
    if element:
        return element.get(
            "properties",
            {},
        )
    return schema.get(
        "properties",
        {},
    )


def _element(schema: Dict[str, Any]) -> Dict[str, Any]:
    """The schema of one element of an array node ({} for anything else)."""
    items = schema.get("items")
    if schema.get("type") == "array" and isinstance(items, dict):
        return items
    return {}


def _dump(document: Any) -> str:
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def _resolve(schema: Dict[str, Any], defs: Dict[str, Any]) -> Dict[str, Any]:
    """The node itself, or the definition its `items` points at (the action element)."""
    items = schema.get("items")
    if isinstance(items, dict) and "$ref" in items:
        return {**schema, "items": defs[items["$ref"].rsplit("/", 1)[-1]]}
    return schema


def _walk(path: List[str], schema: Dict[str, Any], defs: Dict[str, Any], folder: str,
          out: Dict[str, str]) -> None:
    """Adds the files of the node at `path` (and below) to `out`: relative path -> text."""
    dotted = ".".join(path)
    # Only the top-level `actions` is opened up; a `$ref` further down (subactions) is a leaf, or it would never end.
    node = _resolve(schema, defs) if len(path) == 1 else schema
    key = path[-1]

    if not _is_container(node):
        out[f"{folder}/{dotted}.schema.json"] = _dump({key: schema})
        return

    here = f"{folder}/{FOLDER_NAMES.get(key, key) if len(path) == 1 else key}"

    if len(path) == 1 and key == ACTIONS_KEY:
        out[f"{here}/{dotted}.schema.json"] = _dump({"$defs": defs, **schema})
    else:
        out[f"{here}/{dotted}.schema.json"] = _dump({key: schema})

    element = _element(node)
    if element:
        out[f"{here}/{dotted}.item.schema.json"] = _dump({"item": element})

    for child, child_schema in _children(node).items():
        _walk(path + [child], child_schema, defs, here, out)


def expected_tree(full: Dict[str, Any]) -> Dict[str, str]:
    """Every file the tree must hold, from the full schema: relative path (to `general/`) -> text."""
    defs = full.get("$defs", {})
    out: Dict[str, str] = {FULL_FILE: _dump(full)}
    for name, schema in full["properties"].items():
        _walk([name], schema, defs, "", out)

    return {path.lstrip("/"): text for path, text in out.items()}


def response_dirs() -> Dict[str, str]:
    """`schema/response/` of every pack that has one, by pack name."""
    found: Dict[str, str] = {}
    if not os.path.isdir(PACKS_DIR):
        return found
    for pack_name in sorted(os.listdir(PACKS_DIR)):
        response_dir = os.path.join(
            PACKS_DIR,
            pack_name,
            "schema",
            "response",
        )
        if os.path.isdir(response_dir):
            found[pack_name] = response_dir
    return found


def trees_of(response_dir: str) -> List[str]:
    return [tree for tree in TREES if os.path.isfile(os.path.join(
        response_dir,
        tree,
        FULL_FILE,
    ))]


def tree_dir(response_dir: str, tree: str) -> str:
    return os.path.join(response_dir, tree)


def _on_disk(response_dir: str, tree: str) -> Dict[str, str]:
    found: Dict[str, str] = {}
    for base, _, files in os.walk(tree_dir(response_dir, tree)):
        for name in files:
            full_path = os.path.join(base, name)
            with open(full_path, "r", encoding="utf-8", newline="") as schema_file:
                # A checkout with core.autocrlf=true holds CRLF; the generator writes LF. Only the content is compared.
                found[os.path.relpath(
                    full_path,
                    tree_dir(response_dir, tree),
                ).replace(
                    os.sep,
                    "/",
                )] = schema_file.read().replace(
                    "\r\n",
                    "\n",
                )
    return found


def differences(expected: Dict[str, str], actual: Dict[str, str]) -> List[str]:
    problems = [f"missing: {path}" for path in sorted(set(expected) - set(actual))]
    problems += [f"not in the full schema: {path}" for path in sorted(set(actual) - set(expected))]
    for path in sorted(set(expected) & set(actual)):
        if expected[path] != actual[path]:
            problems.append(f"different: {path}")
    return problems


def _check_or_write_tree(response_dir: str, label: str, tree: str, write: bool) -> bool:
    """One tree of one pack: prints what it found and, with `write`, rewrites it. True when it had drifted."""
    with open(
        os.path.join(
            tree_dir(response_dir, tree),
            FULL_FILE,
        ),
        "r",
        encoding="utf-8",
    ) as full_schema_file:
        expected = expected_tree(json.load(full_schema_file))
    actual = _on_disk(response_dir, tree)
    problems = differences(expected, actual)
    if not write:
        if problems:
            print("\n".join(f"{label}/{tree}/{problem}" for problem in problems))
        else:
            print(f"ok: {label}/{tree}, {len(expected)} files match the full schema")
        return bool(problems)
    for path in set(actual) - set(expected):
        os.remove(os.path.join(
            tree_dir(response_dir, tree),
            path,
        ))
    for path, text in expected.items():
        target = os.path.join(
            tree_dir(response_dir, tree),
            path,
        )
        os.makedirs(
            os.path.dirname(target),
            exist_ok=True,
        )
        with open(target, "w", encoding="utf-8", newline="") as schema_file:
            schema_file.write(text)
    for base, dirs, files in os.walk(
        tree_dir(response_dir, tree),
        topdown=False,
    ):
        if not dirs and not files:
            os.rmdir(base)
    print(f"wrote {label}/{tree}: {len(expected)} files, {len(problems)} changes")
    return bool(problems)


def main(argv: List[str]) -> int:
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    write = "--write" in argv
    failed = False
    for pack_name, response_dir in response_dirs().items():
        for tree in trees_of(response_dir):
            drifted = _check_or_write_tree(
                response_dir,
                pack_name,
                tree,
                write,
            )
            failed = failed or drifted
    return 1 if failed and not write else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
