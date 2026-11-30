"""`scripts/describe_class_usage.py` (T-11.5, T-11.9): the three comment lines above every class, and above every function of a `helpers/` module of an `application/` folder, say where it
is used and what for; a test fails when one differs from the files."""
import ast
import os

from tests.support.assembly import ROOT
from tests.scripts.helpers import script

describe = script("describe_class_usage")


def test_the_comment_above_every_class_is_what_the_script_writes_from_the_files():
    different = describe.DescribeClassUsage().differs()
    assert different == [], "run: windows\\Scripts\\python.exe scripts\\describe_class_usage.py --write"


def test_every_top_level_class_and_helper_function_has_the_three_lines_and_a_sentence_for_what_it_is_used_for():
    missing = []
    for top_folder in describe.PRODUCTION_FOLDERS:
        for folder, _, names in os.walk(os.path.join(ROOT, top_folder)):
            if "__pycache__" in folder:
                continue
            for name in names:
                if not name.endswith(".py"):
                    continue
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8") as handle:
                    source = handle.read()
                lines = source.splitlines()
                relative_path = os.path.relpath(path, ROOT).replace(os.sep, "/")
                in_a_helpers_module = "/application/" in relative_path and "/helpers/" in relative_path
                for node in ast.parse(source).body:
                    is_a_function = isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    if not isinstance(
                        node,
                        ast.ClassDef,
                    ) and not (is_a_function and in_a_helpers_module):
                        continue
                    first = min([node.lineno] + [decorator.lineno for decorator in node.decorator_list]) - 1
                    block = []
                    index = first - 1
                    while index >= 0 and lines[index].startswith("#"):
                        block.insert(0, lines[index])
                        index -= 1
                    text = "\n".join(block)
                    has_the_lines = "# Used by:" in text and "# Path:" in text and "# Used for:" in text
                    if not has_the_lines or "(no docstring: add one)" in text:
                        missing.append(f"{os.path.relpath(path, ROOT)}::{node.name}")
    assert missing == []


def test_a_class_used_by_two_files_lists_both_and_a_class_used_by_none_says_so(tmp_path):
    (tmp_path / "engine" / "application").mkdir(parents=True)
    (tmp_path / "tests").mkdir()
    (tmp_path / "engine" / "application" / "tool.py").write_text(
        'class Tool:\n    """Does the work."""\n\n\nclass Alone:\n    """Nobody uses it."""\n',
        encoding="utf-8",
    )
    (tmp_path / "engine" / "application" / "first.py").write_text(
        "from engine.application.tool import Tool\n\n\nclass First:\n    tool: Tool\n",
        encoding="utf-8",
    )
    (tmp_path / "engine" / "application" / "second.py").write_text(
        "from engine.application.tool import Tool\n\n\ndef run():\n    return Tool()\n",
        encoding="utf-8",
    )
    plan = describe.DescribeClassUsage(str(tmp_path)).plan()
    tool_text = plan["engine/application/tool.py"]
    assert "# Used by: `First`, `run()`." in tool_text
    assert "# Path: engine/application/first.py, engine/application/second.py" in tool_text
    assert "# Used for: Does the work." in tool_text
    assert "# Used by: no other production code." in tool_text


def test_a_function_of_a_helpers_module_lists_who_calls_it_and_where(tmp_path):
    helpers_folder = tmp_path / "engine" / "application" / "runtime" / "helpers"
    helpers_folder.mkdir(parents=True)
    (tmp_path / "tests").mkdir()
    (helpers_folder / "count.py").write_text(
        'def count_things():\n    """Counts the things."""\n    return 1\n\n\ndef _private():\n    """Is used by nobody."""\n    return 2\n',
        encoding="utf-8",
    )
    (tmp_path / "engine" / "application" / "runtime" / "user.py").write_text(
        "from engine.application.runtime.helpers.count import count_things\n\n\nclass User:\n    total: int = count_things()\n",
        encoding="utf-8",
    )
    plan = describe.DescribeClassUsage(str(tmp_path)).plan()
    helper_text = plan["engine/application/runtime/helpers/count.py"]
    assert "# Used by: `User`." in helper_text
    assert "# Path: engine/application/runtime/user.py" in helper_text
    assert "# Used for: Counts the things." in helper_text
    assert "# Used by: no other production code." in helper_text
