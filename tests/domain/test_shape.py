"""T-09.2: the shape of the domain folders (docs/tasks/T-09_domain-base-objects/domain-layout.md).

A base object has a root file named after its folder, `value_objects/` (even empty) and optionally `entities/`,
`helpers/` and `errors/`. `llm/` is a container; `llm/request` and `llm/response` hold objects; every object inside `llm/`
is `<object>/<object>.py` plus `value_objects/`. The first test reads the real `domain/` (it passes while it is empty); the
rest break one rule at a time in a small domain built in a temporary folder.
"""
import pytest

from tests.domain.layout_rules import DomainTree, real_tree, shape_violations
from tests.domain.tree_builder import build_tree, nested_object, rooted_object, valid_domain


def _found(files):
    return shape_violations(build_tree(files))


def _without(files, *paths):
    return {rel: content for rel, content in files.items() if rel not in paths}


def test_the_real_domain_has_the_shape_of_the_layout():
    assert shape_violations(real_tree()) == []


def test_an_absent_or_empty_domain_has_no_violation():
    assert shape_violations(DomainTree({})) == []
    assert _found({}) == []


def test_a_correct_domain_has_no_violation():
    assert _found(valid_domain()) == []


def test_every_base_object_of_the_layout_is_accepted():
    files = valid_domain()
    for name, cls in [("prompt", "Prompt"), ("movement", "Movement"), ("model_set", "ModelSet"), ("mcp", "McpServer"),
                      ("step", "Step"), ("flow", "Flow"), ("profile", "Profile"), ("session", "Session"),
                      ("agent_configuration", "AgentConfiguration")]:
        files.update(rooted_object(f"base_objects/{name}", name, cls))
    files["base_objects/profile/errors/__init__.py"] = ""
    files["base_objects/profile/helpers/__init__.py"] = ""
    files["base_objects/_shared/errors/__init__.py"] = ""
    assert _found(files) == []


def test_entities_are_optional_an_object_without_them_is_valid():
    files = valid_domain()
    for path in ("base_objects/user/entities/__init__.py", "base_objects/_shared/entities/__init__.py"):
        del files[path]
    assert _found(files) == []


def test_an_empty_section_holds_only_its_init():
    files = valid_domain()
    assert files["base_objects/user/entities/__init__.py"] == ""
    assert _found(files) == []


@pytest.mark.parametrize("name, change, message", [
    ("no root file", lambda f: _without(f, "base_objects/user/user.py"), "the root file user.py is missing"),
    ("no value_objects folder", lambda f: _without(f, "base_objects/user/value_objects/__init__.py"), "value_objects/ is missing"),
    ("a stray file", lambda f: {**f, "base_objects/user/helper.py": "x = 1\n"}, "must be its root file"),
    ("a section that is not allowed", lambda f: {**f, "base_objects/user/extra/__init__.py": ""}, "not allowed here"),
    ("an unknown base object", lambda f: {**f, "base_objects/widgets/__init__.py": ""}, "not a base object of the layout"),
    ("a hyphen in a folder", lambda f: {**f, "base_objects/model-set/__init__.py": ""}, "not a valid package name"),
    ("a name that shadows Python", lambda f: {**f, "base_objects/user/value_objects/id.py": "class UserId:\n    pass\n"}, "shadows a Python name"),
    ("a generic name", lambda f: {**f, "base_objects/user/value_objects/status.py": "class UserStatus:\n    pass\n"}, "shadows a Python name"),
    ("two public classes in a value object", lambda f: {**f, "base_objects/user/value_objects/name.py": "class A:\n    pass\n\n\nclass B:\n    pass\n"}, "more than one public class"),
    ("two public classes in an entity", lambda f: {**f, "base_objects/user/entities/pair.py": "class A:\n    pass\n\n\nclass B:\n    pass\n"}, "more than one public class"),
    ("a root file with no class", lambda f: {**f, "base_objects/user/user.py": "VALUE = 1\n"}, "defines no public class"),
    ("a root file that is not re-exported", lambda f: {**f, "base_objects/user/__init__.py": ""}, "does not re-export the root file"),
    ("a folder inside a section", lambda f: {**f, "base_objects/user/value_objects/sub/__init__.py": ""}, "sections hold only .py files"),
    ("a file that is not python in a section", lambda f: {**f, "base_objects/user/entities/data.json": "{}"}, "sections hold only .py files"),
    ("a stray folder in domain", lambda f: {**f, "entities/__init__.py": ""}, "only base_objects/ and operations/"),
    ("a stray file in base_objects", lambda f: {**f, "base_objects/notes.py": "x = 1\n"}, "only object folders"),
    ("a stray folder in llm", lambda f: {**f, "base_objects/llm/extra/__init__.py": ""}, "not one of _shared, request, response"),
    ("a stray file in llm", lambda f: {**f, "base_objects/llm/extra.py": "x = 1\n"}, "llm/ is only a container"),
    ("llm/request without its root file", lambda f: _without(f, "base_objects/llm/request/request.py"), "request.py is missing"),
    ("llm/response without its root file", lambda f: _without(f, "base_objects/llm/response/response.py"), "response.py is missing"),
    ("an object of llm without value_objects", lambda f: _without(f, "base_objects/llm/response/user_goal/value_objects/__init__.py"), "value_objects/ is missing"),
    ("an object of llm without its root", lambda f: _without(f, "base_objects/llm/response/user_goal/user_goal.py"), "user_goal.py is missing"),
    ("an object of llm with an extra section", lambda f: {**f, "base_objects/llm/response/user_goal/entities/__init__.py": ""}, "not allowed here"),
    ("llm/_shared without value_objects", lambda f: _without(f, "base_objects/llm/_shared/value_objects/__init__.py"), "value_objects/ is missing"),
    ("operations with a folder inside a folder", lambda f: {**f, "operations/failure/deep/__init__.py": ""}, "sections hold only .py files"),
    ("operations with a stray file", lambda f: {**f, "operations/rule.py": "x = 1\n"}, "holds folders, one per purpose"),
    ("a file that cannot be parsed", lambda f: {**f, "base_objects/user/value_objects/rule.py": "def broken(:\n"}, "cannot be parsed"),
])
def test_a_broken_rule_is_found(name, change, message):
    found = _found(change(valid_domain()))
    assert any(message in violation for violation in found), (name, found)


def test_a_folder_without_init_is_found():
    files = valid_domain()
    files["base_objects/user/entities/pair.py"] = "class Pair:\n    pass\n"
    tree = build_tree(files)
    del tree.files["base_objects/user/entities/__init__.py"]
    assert any("entities/: no __init__.py" in violation for violation in shape_violations(tree))


def test_the_provider_enums_may_share_one_file():
    files = valid_domain()
    files["base_objects/llm/_shared/value_objects/known_models.py"] = "class OpenAIModels:\n    pass\n\n\nclass GoogleModels:\n    pass\n"
    assert _found(files) == []


def test_helpers_may_hold_several_classes_and_functions():
    files = valid_domain()
    files["base_objects/user/helpers/__init__.py"] = ""
    files["base_objects/user/helpers/checks.py"] = "class A:\n    pass\n\n\nclass B:\n    pass\n\n\ndef f():\n    pass\n"
    assert _found(files) == []


def test_an_object_inside_llm_follows_the_same_shape():
    files = valid_domain()
    files.update(nested_object("base_objects/llm/request/temperature", "temperature", "Temperature"))
    files["base_objects/llm/response/user_goal/value_objects/summary.py"] = "class Summary:\n    pass\n"
    assert _found(files) == []


def test_the_loader_reads_the_files_of_a_folder_and_skips_bytecode(tmp_path):
    (tmp_path / "base_objects" / "user").mkdir(parents=True)
    (tmp_path / "base_objects" / "user" / "__pycache__").mkdir()
    (tmp_path / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "base_objects" / "user" / "user.py").write_text("class User:\n    pass\n", encoding="utf-8")
    (tmp_path / "base_objects" / "user" / "data.json").write_text("{}", encoding="utf-8")
    (tmp_path / "base_objects" / "user" / "__pycache__" / "user.cpython-314.pyc").write_bytes(b"\x00")
    tree = DomainTree.load(tmp_path)
    assert sorted(tree.files) == ["__init__.py", "base_objects/user/data.json", "base_objects/user/user.py"]
    assert tree.text("base_objects/user/user.py") == "class User:\n    pass\n"
    assert tree.dirs == {"base_objects", "base_objects/user"}
    assert DomainTree.load(tmp_path / "nowhere").is_empty()
