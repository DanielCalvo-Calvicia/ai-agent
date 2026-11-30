"""Builds a small domain in memory, so each rule of the guard tests is tried on code that breaks it (T-09.2).

`build_tree({"base_objects/user/user.py": "class User: ..."})` returns a `DomainTree` and, unless told not to, adds an empty
`__init__.py` to every folder that has none. Nothing is written to the disk. The `*_object` helpers return the files of a
correct object, so a test starts from a tree that passes and breaks one thing.
"""
from __future__ import annotations

from typing import Dict

from tests.architecture.domain_guard.layout_rules import DomainTree


def build_tree(files: Dict[str, str], auto_init: bool = True) -> DomainTree:
    """The files as a DomainTree. A file whose content is None is left out."""
    kept = {rel: content for rel, content in files.items() if content is not None}
    tree = DomainTree(kept)
    if auto_init and kept:
        for folder in [""] + sorted(tree.dirs):
            init = f"{folder}/__init__.py" if folder else "__init__.py"
            tree.files.setdefault(init, "")
    return tree


def rooted_object(path: str, root: str, cls: str, sections=(
    "value_objects",
    "entities",
)) -> Dict[str, str]:
    """A base object that follows the layout: root file, re-export and its sections (empty ones keep the __init__.py)."""
    files = {
        f"{path}/__init__.py": f"from .{root} import {cls}\n",
        f"{path}/{root}.py": f"class {cls}:\n    pass\n",
    }
    for section in sections:
        files[f"{path}/{section}/__init__.py"] = ""
    return files


def nested_object(path: str, name: str, cls: str) -> Dict[str, str]:
    """An object folder inside llm/ (`intent`, `action`...): root file plus value_objects/."""
    return rooted_object(path, name, cls, sections=("value_objects",))


def valid_domain() -> Dict[str, str]:
    """A small domain that passes the shape rules: `user`, `_shared`, `llm/_shared`, `llm/request` and `llm/response`."""
    files: Dict[str, str] = {}
    files.update(rooted_object("base_objects/user", "user", "User"))
    files["base_objects/_shared/value_objects/__init__.py"] = ""
    files["base_objects/_shared/entities/__init__.py"] = ""
    files["base_objects/llm/_shared/value_objects/__init__.py"] = ""
    files["base_objects/llm/_shared/entities/__init__.py"] = ""
    files.update(nested_object("base_objects/llm/_shared/intent", "intent", "Intent"))
    files.update(rooted_object("base_objects/llm/request", "request", "Request", sections=()))
    files.update(nested_object("base_objects/llm/request/message", "message", "Message"))
    files.update(rooted_object("base_objects/llm/response", "response", "Response", sections=()))
    files.update(nested_object("base_objects/llm/response/user_goal", "user_goal", "UserGoal"))
    return files
