"""T-10.2, T-11, T-13.3: the shape of `application/`: the 19 units, their sub-folders, one public class per file, the names."""
import pytest

from tests.architecture.application_guard.layout_rules import PACKAGES, shape_violations, real_tree
from tests.architecture.domain_guard.tree_builder import build_tree

CLASS = "class A:\n    pass\n"
GOOD = {f"{package}/a.py": CLASS for package in PACKAGES if package not in ("ports", "dtos")}
GOOD["ports/outbound/a_port.py"] = "class APort:\n    pass\n"
GOOD["dtos/inbound/a_dto.py"] = "class ADTO:\n    pass\n"
GOOD["dtos/outbound/llm.py"] = "from domain.x import Y\n__all__ = ['Y']\n"


def _with(path, source=CLASS):
    files = dict(GOOD)
    files[path] = source
    return shape_violations(build_tree(files))


def test_the_real_application_has_the_shape():
    assert shape_violations(real_tree()) == []


def test_the_real_application_has_the_nineteen_units():
    tree = real_tree()
    assert len(PACKAGES) == 19 and all(tree.is_dir(package) for package in PACKAGES)


def test_a_correct_small_application_passes():
    assert shape_violations(build_tree(GOOD)) == []


def test_an_empty_application_has_no_violation():
    assert shape_violations(build_tree({})) == []


def test_a_missing_unit_is_found():
    files = {key: text for key, text in GOOD.items() if not key.startswith("engine/profile/")}
    assert any("engine/profile/: the package is missing" in line for line in shape_violations(build_tree(files)))


def test_a_folder_that_is_not_in_the_layout_is_found():
    assert any("not a folder of the layout" in line for line in _with("utils/a.py"))


def test_a_unit_that_is_not_in_a_group_is_found():
    assert any("engine/utils: not a unit of the layout" in line for line in _with("engine/utils/a.py"))
    assert any("gateways/utils: not a unit of the layout" in line for line in _with("gateways/utils/a.py"))


def test_a_file_directly_in_a_group_is_found():
    assert any("must be inside a package" in line for line in _with("engine/loose.py", "x = 1\n"))


def test_a_folder_a_unit_may_not_have_is_found():
    assert any("gateways/settings/deep/: not allowed here" in line for line in _with("gateways/settings/deep/a.py"))
    assert any("engine/steps/other/: not allowed here" in line for line in _with("engine/steps/other/a.py"))


def test_a_sub_folder_that_is_allowed_passes():
    files = dict(GOOD)
    files.update({"engine/steps/code/a.py": CLASS, "engine/llm/schemas/a.py": CLASS})
    assert shape_violations(build_tree(files)) == []


def test_a_file_directly_in_application_is_found():
    assert any("must be inside a package" in line for line in _with("loose.py", "x = 1\n"))


def test_two_public_classes_in_one_file_are_found():
    assert any("more than one public class" in line for line in _with(
        "gateways/tools/a.py",
        "class A:\n    pass\nclass B:\n    pass\n",
    ))


def test_a_private_class_beside_the_public_one_is_fine():
    assert _with("gateways/tools/a.py", "class A:\n    pass\nclass _B:\n    pass\n") == []


@pytest.mark.parametrize(
    "path",
    [
        "dtos/outbound/tools.py",
        "engine/steps/named_functions.py",
        "engine/steps/code/code_steps.py",
    ],
)
def test_the_re_export_files_and_the_name_tables_may_hold_many_names(path):
    assert _with(path, "class A: pass\nclass B: pass\n") == []


@pytest.mark.parametrize("name", ["utils", "helpers", "common", "base", "manager", "type", "id"])
def test_a_generic_file_name_is_found(name):
    assert any("too generic" in line for line in _with(f"gateways/tools/{name}.py"))


def test_a_file_of_ports_must_end_in_port():
    assert any("*_port.py" in line for line in _with("ports/outbound/llm.py"))


def test_a_file_of_the_inbound_dtos_must_end_in_dto():
    assert any("*_dto.py" in line for line in _with("dtos/inbound/request.py"))


def test_a_missing_init_is_found():
    tree = build_tree(GOOD, auto_init=False)
    assert any("no __init__.py" in line for line in shape_violations(tree))


def test_a_bad_package_or_module_name_is_found():
    assert any("not a valid package name" in line for line in _with("gateways/tools/Bad/a.py"))
    assert any("not a valid module name" in line for line in _with("gateways/tools/Bad.py"))


FUNCTIONS_ONLY = "def count_things():\n    return 1\n"


def test_a_module_of_functions_only_goes_in_a_helpers_folder():
    assert any("functions only goes in a helpers/ folder" in line for line in _with(
        "engine/flow/count.py",
        FUNCTIONS_ONLY,
    ))
    assert _with("engine/flow/helpers/count.py", FUNCTIONS_ONLY) == []


def test_a_helpers_folder_holds_no_class():
    assert any("does not belong in helpers/" in line for line in _with(
        "engine/flow/helpers/thing.py",
        CLASS,
    ))


def test_a_module_with_a_class_and_functions_is_an_object_and_stays_out_of_helpers():
    assert _with("engine/flow/thing.py", CLASS + "\n\n" + FUNCTIONS_ONLY) == []
