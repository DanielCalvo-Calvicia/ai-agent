"""The rules of the skill `readable-explicit-code`, as code, for every folder of Python code, tests included (T-11.4).

Run `python -m tests.readable_code.readable_rules [folder or file ...]` (from the project root) to list what breaks a rule; `test_readable_code.py` fails when anything does.
The rules are the ones a program can check:

- no `lambda`;
- no nested comprehension, and no comprehension that filters AND changes what it collects (a filter that collects the item itself, or an attribute of it, is fine);
- no nested ternary, and a ternary of 60 characters or less on one line (longer: a full `if / else`);
- one statement per line: no `;`, and nothing after the colon of `if`, `for`, `while`, `with`, `def` or `class` on the same line;
- no chain of three calls or more (`a.b().c().d()`): use named intermediate values;
- no walrus operator;
- a call or a collection with two or more elements has one element per line when an argument is a call, the line is long or the elements share a line (`call_layout.py`, rule `crowded call`);
- every attribute of an object (`self.name`) is declared at the top of the class with its type (`name: Type`, before the methods) and set in `__init__`: a method may change it, never create it (dataclasses, enums, named tuples, typed dicts, pydantic models and protocols declare their fields themselves);
- no single-letter name, no abbreviation from `ABBREVIATED_NAMES` and no generic name from `GENERIC_NAMES` for a variable, a parameter, a loop variable or an `except ... as` name.
  Names of attributes and dataclass fields are not checked here: they are the vocabulary of the domain (`.value`) and all their users would change.
"""
from __future__ import annotations

import ast
import io
import os
import sys
import tokenize
from typing import Dict, Iterable, List, Tuple

from tests.readable_code.call_layout import problems_in as crowded_call_problems

MAXIMUM_TERNARY_LENGTH = 60
PRODUCTION_FOLDERS = [
    "engine",
    "session_runtime",
    "client_connection",
    "composition_root",
    "scripts",
    "tests",
]

SINGLE_LETTER_NAMES = set("abcdefghijklmnopqrstuvwxyz")
ABBREVIATED_NAMES = {
    "msg",
    "cfg",
    "res",
    "req",
    "resp",
    "val",
    "vals",
    "arr",
    "obj",
    "num",
    "err",
    "ctx",
    "tmp",
    "cnt",
    "idx",
    "btn",
    "usr",
    "exc",
    "env",
    "conf",
    "attr",
    "attrs",
    "lst",
    "seq",
    "ret",
    "proc",
    "prev",
    "curr",
    "cur",
    "ptr",
    "buf",
    "elem",
    "el",
    "fn",
    "cb",
    "kw",
    "ex",
    "param",
    "params",
    "dict_",
    "str_",
    "cls_",
    "id_",
}
GENERIC_NAMES = {"data", "info", "item", "thing", "value", "result", "temp", "stuff"}
FORBIDDEN_NAMES = SINGLE_LETTER_NAMES | ABBREVIATED_NAMES | GENERIC_NAMES
ALLOWED_NAMES = {"_", "self", "cls"}

Problem = Tuple[int, str, str]


def _call_chain_length(node: ast.AST) -> int:
    length = 0
    while isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        length += 1
        node = node.func.value
    return length


def _is_comprehension(node: ast.AST) -> bool:
    return isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp))


def _collected_element(node: ast.AST) -> ast.AST:
    if isinstance(node, ast.DictComp):
        return node.value
    return node.elt  # type: ignore[attr-defined]


def _contains_comprehension(node: ast.AST) -> bool:
    for child in ast.walk(node):
        if child is not node and _is_comprehension(child):
            return True
    return False


def _block_on_one_line(node: ast.AST) -> bool:
    first_in_body = node.body[0]  # type: ignore[attr-defined]
    if first_in_body.lineno != node.lineno:  # type: ignore[attr-defined]
        return False
    is_docstring = isinstance(
        first_in_body,
        ast.Expr,
    ) and isinstance(
        first_in_body.value,
        ast.Constant,
    )
    return not is_docstring


def _bound_name(node: ast.AST) -> str:
    if isinstance(node, ast.arg):
        return node.arg
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
        return node.id
    if isinstance(node, ast.ExceptHandler) and node.name:
        return node.name
    return ""


CONSTRUCTOR_NAMES = ("__init__", "__post_init__")


def _self_attributes_assigned_in(function_node: ast.AST) -> List[Tuple[str, int]]:
    assigned: List[Tuple[str, int]] = []
    for node in ast.walk(function_node):
        targets: List[ast.AST] = []
        if isinstance(node, ast.Assign):
            targets = list(node.targets)
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
            targets = [node.target]
        for target in targets:
            for part in ast.walk(target):
                is_self_attribute = isinstance(
                    part,
                    ast.Attribute,
                ) and isinstance(
                    part.value,
                    ast.Name,
                ) and part.value.id == "self"
                if is_self_attribute and isinstance(part.ctx, ast.Store):
                    assigned.append((part.attr, part.lineno))
    return assigned


CLASSES_WITH_THEIR_OWN_FIELDS = {
    "Enum",
    "IntEnum",
    "StrEnum",
    "NamedTuple",
    "TypedDict",
    "BaseModel",
    "Protocol",
}


def _simple_name_of(node: ast.AST) -> str:
    """The last name of an expression: `a.b` is `b`, `b` is `b`, anything else is empty."""
    if isinstance(node, ast.Attribute):
        return node.attr
    return getattr(node, "id", "")


def _is_declared_by_the_language(class_node: ast.ClassDef) -> bool:
    """A dataclass, an enum, a named tuple, a typed dict, a pydantic model or a protocol declares its fields itself."""
    for decorator in class_node.decorator_list:
        target = decorator
        if isinstance(decorator, ast.Call):
            target = decorator.func
        decorator_name = _simple_name_of(target)
        if decorator_name == "dataclass":
            return True
    for base in class_node.bases:
        target = base.value if isinstance(base, ast.Subscript) else base
        base_name = _simple_name_of(target)
        if base_name in CLASSES_WITH_THEIR_OWN_FIELDS:
            return True
    return False


def _attributes_assigned_outside_the_constructor(class_node: ast.ClassDef) -> List[Problem]:
    """Every attribute of the object (`self.name`) is declared at the top of the class with its type (`name: Type`, before the methods) and set in the constructor, so a
    reader sees all the state of the object in one place. A method may change an attribute; it may not be the first place that creates it."""
    if _is_declared_by_the_language(class_node):
        return []

    declared_at_class_level = set()
    given_a_value_at_class_level = set()
    set_in_constructor = set()
    for statement in class_node.body:
        if isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name):
            declared_at_class_level.add(statement.target.id)
            if statement.value is not None:
                given_a_value_at_class_level.add(statement.target.id)
        elif isinstance(
            statement,
            (ast.FunctionDef, ast.AsyncFunctionDef),
        ) and statement.name in CONSTRUCTOR_NAMES:
            for attribute_name, _ in _self_attributes_assigned_in(statement):
                set_in_constructor.add(attribute_name)

    problems: List[Problem] = []
    reported_names = set()
    for statement in class_node.body:
        if not isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for attribute_name, line in _self_attributes_assigned_in(statement):
            if attribute_name in reported_names:
                continue
            if attribute_name not in declared_at_class_level:
                message = f"self.{attribute_name} has no declaration at the top of the class: add `{attribute_name}: Type` before the methods"
                problems.append((line, "self attribute", message))
                reported_names.add(attribute_name)
            elif statement.name not in CONSTRUCTOR_NAMES and attribute_name not in set_in_constructor | given_a_value_at_class_level:
                message = f"self.{attribute_name} is first set in {statement.name}(): set it in __init__"
                problems.append((line, "self attribute", message))
                reported_names.add(attribute_name)
    return problems


def violations_in_source(source: str) -> List[Problem]:
    """(line, rule, message) for everything in a source text that breaks a rule."""
    found: List[Problem] = []
    tree = ast.parse(source)

    class_field_names = set()
    for class_node in ast.walk(tree):
        if not isinstance(class_node, ast.ClassDef):
            continue
        for statement in class_node.body:
            if isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name):
                class_field_names.add(id(statement.target))
            elif isinstance(statement, ast.Assign):
                for target in statement.targets:
                    if isinstance(target, ast.Name):
                        class_field_names.add(id(target))

    for node in ast.walk(tree):
        line = getattr(node, "lineno", 0)
        if isinstance(node, ast.Lambda):
            found.append((line, "lambda", "a lambda: write a named function"))
        elif isinstance(node, ast.NamedExpr):
            found.append((line, "walrus", "the walrus operator: assign on its own line"))
        elif isinstance(node, ast.IfExp):
            is_nested = isinstance(node.body, ast.IfExp) or isinstance(node.orelse, ast.IfExp)
            segment = ast.get_source_segment(source, node) or ""
            if is_nested:
                found.append((line, "ternary", "a nested ternary: write if / elif / else"))
            elif len(segment) > MAXIMUM_TERNARY_LENGTH or "\n" in segment:
                found.append((
                    line,
                    "ternary",
                    "a ternary of more than 60 characters: write if / else",
                ))
        elif _is_comprehension(node):
            has_filter = any(generator.ifs for generator in node.generators)  # type: ignore[attr-defined]
            if len(node.generators) > 1 or _contains_comprehension(node):  # type: ignore[attr-defined]
                found.append((line, "comprehension", "a nested comprehension: write for loops"))
            elif has_filter:
                element = _collected_element(node)
                if not isinstance(element, (ast.Name, ast.Attribute, ast.Constant)):
                    found.append((
                        line,
                        "comprehension",
                        "a comprehension that filters and transforms: write a for loop",
                    ))
        elif isinstance(node, ast.Call) and _call_chain_length(node) >= 3:
            found.append((
                line,
                "method chain",
                "a chain of three calls or more: use named intermediate values",
            ))
        elif isinstance(
            node,
            (
                ast.If,
                ast.For,
                ast.While,
                ast.With,
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef,
            ),
        ):
            if _block_on_one_line(node):
                found.append((
                    line,
                    "one line",
                    "a block on one line: put the body on its own lines",
                ))

        name = "" if id(node) in class_field_names else _bound_name(node)
        if name and name not in ALLOWED_NAMES and name in FORBIDDEN_NAMES:
            if name in SINGLE_LETTER_NAMES:
                found.append((line, "name", f"the single-letter name {name!r}: say what it is"))
            elif name in ABBREVIATED_NAMES:
                found.append((line, "name", f"the abbreviated name {name!r}: write the whole word"))
            else:
                found.append((line, "name", f"the generic name {name!r}: say what the thing is"))

    for class_node in ast.walk(tree):
        if isinstance(class_node, ast.ClassDef):
            found.extend(_attributes_assigned_outside_the_constructor(class_node))

    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.OP and token.string == ";":
            found.append((token.start[0], "semicolon", "two statements on one line"))
    found.extend(crowded_call_problems(source))
    return sorted(set(found))


def python_files(paths: Iterable[str]) -> List[str]:
    files: List[str] = []
    for path in paths:
        if os.path.isfile(path):
            files.append(path)
            continue
        for folder, _, names in os.walk(path):
            if "__pycache__" in folder:
                continue
            for name in sorted(names):
                if name.endswith(".py"):
                    files.append(os.path.join(folder, name))
    return sorted(files)


def violations_in_paths(paths: Iterable[str]) -> Dict[str, List[Problem]]:
    found: Dict[str, List[Problem]] = {}
    for path in python_files(paths):
        with open(path, encoding="utf-8") as handle:
            source = handle.read()
        problems = violations_in_source(source)
        if problems:
            found[path.replace(os.sep, "/")] = problems
    return found


def main(arguments: List[str]) -> int:
    paths = arguments or PRODUCTION_FOLDERS
    found = violations_in_paths(paths)
    total = 0
    for path, problems in found.items():
        for line, rule, message in problems:
            print(f"{path}:{line}: [{rule}] {message}")
            total += 1
    print(f"{total} problem(s) in {len(found)} file(s)")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
