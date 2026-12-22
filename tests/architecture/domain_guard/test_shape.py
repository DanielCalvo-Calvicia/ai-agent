"""T-09.2: the shape of the domain folders (docs/tasks/T-09_domain-base-objects/domain-layout.md).

A base object has a root file named after its folder, `value_objects/` (even empty) and optionally `entities/`,
`helpers/` and `errors/`. `llm/` is a container; `llm/request` and `llm/response` hold objects; every object inside `llm/`
is `<object>/<object>.py` plus `value_objects/`. The first test reads the real `domain/` (it passes while it is empty); the
rest break one rule at a time in a small domain built in a temporary folder.
"""
import pytest

from tests.architecture.domain_guard.layout_rules import DomainTree, real_tree, shape_violations
from tests.architecture.domain_guard.tree_builder import build_tree, nested_object, rooted_object, valid_domain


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
    for name, cls in [
        ("pack", "Pack"),
        ("prompt", "Prompt"),
        ("movement", "Movement"),
        ("model_set", "ModelSet"),
        ("mcp", "McpServer"),
        ("step", "Step"),
        ("flow", "Flow"),
        ("profile", "Profile"),
        ("session", "Session"),
        ("agent_configuration", "AgentConfiguration"),
    ]:
        files.update(rooted_object(f"base_objects/{name}", name, cls))
    files["base_objects/profile/errors/__init__.py"] = ""
    files["base_objects/profile/helpers/__init__.py"] = ""
    files["base_objects/_shared/errors/__init__.py"] = ""
    assert _found(files) == []


def test_entities_are_optional_an_object_without_them_is_valid():
    files = valid_domain()
    for path in (
        "base_objects/user/entities/__init__.py",
        "base_objects/_shared/entities/__init__.py",
    ):
        del files[path]
    assert _found(files) == []


def test_an_empty_section_holds_only_its_init():
    files = valid_domain()
    assert files["base_objects/user/entities/__init__.py"] == ""
    assert _found(files) == []


def _change_no_root_file(files):
    return _without(files, "base_objects/user/user.py")


def _change_no_value_objects_folder(files):
    return _without(files, "base_objects/user/value_objects/__init__.py")


def _change_a_stray_file(files):
    return {**files, "base_objects/user/helper.py": "x = 1\n"}


def _change_a_section_that_is_not_allowed(files):
    return {**files, "base_objects/user/extra/__init__.py": ""}


def _change_an_unknown_base_object(files):
    return {**files, "base_objects/widgets/__init__.py": ""}


def _change_a_hyphen_in_a_folder(files):
    return {**files, "base_objects/model-set/__init__.py": ""}


def _change_a_name_that_shadows_python(files):
    return {**files, "base_objects/user/value_objects/id.py": "class UserId:\n    pass\n"}


def _change_a_generic_name(files):
    return {
        **files,
        "base_objects/user/value_objects/status.py": "class UserStatus:\n    pass\n",
    }


def _change_two_public_classes_in_a_value_object(files):
    return {
        **files,
        "base_objects/user/value_objects/name.py": "class A:\n    pass\n\n\nclass B:\n    pass\n",
    }


def _change_two_public_classes_in_an_entity(files):
    return {
        **files,
        "base_objects/user/entities/pair.py": "class A:\n    pass\n\n\nclass B:\n    pass\n",
    }


def _change_a_root_file_with_no_class(files):
    return {**files, "base_objects/user/user.py": "VALUE = 1\n"}


def _change_a_root_file_that_is_not_re_exported(files):
    return {**files, "base_objects/user/__init__.py": ""}


def _change_a_folder_inside_a_section(files):
    return {**files, "base_objects/user/value_objects/sub/__init__.py": ""}


def _change_a_file_that_is_not_python_in_a_section(files):
    return {**files, "base_objects/user/entities/data.json": "{}"}


def _change_a_stray_folder_in_domain(files):
    return {**files, "entities/__init__.py": ""}


def _change_a_stray_file_in_base_objects(files):
    return {**files, "base_objects/notes.py": "x = 1\n"}


def _change_a_stray_folder_in_llm(files):
    return {**files, "base_objects/llm/extra/__init__.py": ""}


def _change_a_stray_file_in_llm(files):
    return {**files, "base_objects/llm/extra.py": "x = 1\n"}


def _change_llm_request_without_its_root_file(files):
    return _without(files, "base_objects/llm/request/request.py")


def _change_llm_response_without_its_root_file(files):
    return _without(files, "base_objects/llm/response/response.py")


def _change_an_object_of_llm_without_value_objects(files):
    return _without(files, "base_objects/llm/response/user_goal/value_objects/__init__.py")


def _change_an_object_of_llm_without_its_root(files):
    return _without(files, "base_objects/llm/response/user_goal/user_goal.py")


def _change_an_object_of_llm_with_an_extra_section(files):
    return {**files, "base_objects/llm/response/user_goal/entities/__init__.py": ""}


def _change_llm_shared_without_value_objects(files):
    return _without(files, "base_objects/llm/_shared/value_objects/__init__.py")


def _change_operations_with_a_folder_inside_a_folder(files):
    return {**files, "operations/failure/deep/__init__.py": ""}


def _change_operations_with_a_stray_file(files):
    return {**files, "operations/rule.py": "x = 1\n"}


def _change_a_file_that_cannot_be_parsed(files):
    return {**files, "base_objects/user/value_objects/rule.py": "def broken(:\n"}


@pytest.mark.parametrize(
    "name, change, message",
    [
        (
            "no root file",
            _change_no_root_file,
            "the root file user.py is missing",
        ),
        (
            "no value_objects folder",
            _change_no_value_objects_folder,
            "value_objects/ is missing",
        ),
        (
            "a stray file",
            _change_a_stray_file,
            "must be its root file",
        ),
        (
            "a section that is not allowed",
            _change_a_section_that_is_not_allowed,
            "not allowed here",
        ),
        (
            "an unknown base object",
            _change_an_unknown_base_object,
            "not a base object of the layout",
        ),
        (
            "a hyphen in a folder",
            _change_a_hyphen_in_a_folder,
            "not a valid package name",
        ),
        (
            "a name that shadows Python",
            _change_a_name_that_shadows_python,
            "shadows a Python name",
        ),
        (
            "a generic name",
            _change_a_generic_name,
            "shadows a Python name",
        ),
        (
            "two public classes in a value object",
            _change_two_public_classes_in_a_value_object,
            "more than one public class",
        ),
        (
            "two public classes in an entity",
            _change_two_public_classes_in_an_entity,
            "more than one public class",
        ),
        (
            "a root file with no class",
            _change_a_root_file_with_no_class,
            "defines no public class",
        ),
        (
            "a root file that is not re-exported",
            _change_a_root_file_that_is_not_re_exported,
            "does not re-export the root file",
        ),
        (
            "a folder inside a section",
            _change_a_folder_inside_a_section,
            "sections hold only .py files",
        ),
        (
            "a file that is not python in a section",
            _change_a_file_that_is_not_python_in_a_section,
            "sections hold only .py files",
        ),
        (
            "a stray folder in domain",
            _change_a_stray_folder_in_domain,
            "only base_objects/ and operations/",
        ),
        (
            "a stray file in base_objects",
            _change_a_stray_file_in_base_objects,
            "only object folders",
        ),
        (
            "a stray folder in llm",
            _change_a_stray_folder_in_llm,
            "not one of _shared, request, response",
        ),
        (
            "a stray file in llm",
            _change_a_stray_file_in_llm,
            "llm/ is only a container",
        ),
        (
            "llm/request without its root file",
            _change_llm_request_without_its_root_file,
            "request.py is missing",
        ),
        (
            "llm/response without its root file",
            _change_llm_response_without_its_root_file,
            "response.py is missing",
        ),
        (
            "an object of llm without value_objects",
            _change_an_object_of_llm_without_value_objects,
            "value_objects/ is missing",
        ),
        (
            "an object of llm without its root",
            _change_an_object_of_llm_without_its_root,
            "user_goal.py is missing",
        ),
        (
            "an object of llm with an extra section",
            _change_an_object_of_llm_with_an_extra_section,
            "not allowed here",
        ),
        (
            "llm/_shared without value_objects",
            _change_llm_shared_without_value_objects,
            "value_objects/ is missing",
        ),
        (
            "operations with a folder inside a folder",
            _change_operations_with_a_folder_inside_a_folder,
            "sections hold only .py files",
        ),
        (
            "operations with a stray file",
            _change_operations_with_a_stray_file,
            "holds folders, one per purpose",
        ),
        (
            "a file that cannot be parsed",
            _change_a_file_that_cannot_be_parsed,
            "cannot be parsed",
        ),
    ],
)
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
    files.update(nested_object(
        "base_objects/llm/request/temperature",
        "temperature",
        "Temperature",
    ))
    files["base_objects/llm/response/user_goal/value_objects/summary.py"] = "class Summary:\n    pass\n"
    assert _found(files) == []


def test_the_loader_reads_the_files_of_a_folder_and_skips_bytecode(tmp_path):
    (tmp_path / "base_objects" / "user").mkdir(parents=True)
    (tmp_path / "base_objects" / "user" / "__pycache__").mkdir()
    (tmp_path / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "base_objects" / "user" / "user.py").write_text(
        "class User:\n    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "base_objects" / "user" / "data.json").write_text("{}", encoding="utf-8")
    (tmp_path / "base_objects" / "user" / "__pycache__" / "user.cpython-314.pyc").write_bytes(b"\x00")
    tree = DomainTree.load(tmp_path)
    assert sorted(tree.files) == [
        "__init__.py",
        "base_objects/user/data.json",
        "base_objects/user/user.py",
    ]
    assert tree.text("base_objects/user/user.py") == "class User:\n    pass\n"
    assert tree.dirs == {"base_objects", "base_objects/user"}
    assert DomainTree.load(tmp_path / "nowhere").is_empty()
