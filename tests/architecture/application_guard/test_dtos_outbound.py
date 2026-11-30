"""T-10.2: the files of `dtos/outbound` are re-exports of the domain classes an adapter may use (D4): `from domain... import` and `__all__`, nothing else."""
from tests.architecture.application_guard.layout_rules import reexport_violations, real_tree
from tests.architecture.domain_guard.tree_builder import build_tree

GOOD = '"""The classes of the LLM call."""\nfrom engine.domain.base_objects.llm.request.request import Request\n\n__all__ = ["Request"]\n'


def _found(source, path="dtos/outbound/llm.py"):
    return reexport_violations(build_tree({path: source}))


def test_the_real_re_exports_are_only_re_exports():
    assert reexport_violations(real_tree()) == []


def test_a_good_re_export_passes():
    assert _found(GOOD) == []


def test_a_file_with_a_function_a_class_or_a_value_is_found():
    for extra in ("def f():\n    return 1\n", "class A:\n    pass\n", "X = 1\n"):
        assert any("holds more than" in line for line in _found(GOOD + extra)), extra


def test_an_import_that_is_not_the_domain_is_found():
    assert any("holds more than" in line for line in _found("import json\n__all__ = []\n"))
    assert any("holds more than" in line for line in _found("from engine.application.ports.outbound.llm_port import X\n__all__ = ['X']\n"))


def test_a_missing_all_is_found():
    assert any("no __all__" in line for line in _found("from engine.domain.base_objects.llm.request.request import Request\n"))


def test_other_folders_are_not_checked_here():
    assert reexport_violations(build_tree({"mappers/a.py": "def f():\n    return 1\n"})) == []
