"""T-10.2: `ports/` holds abstract classes only: no behaviour, no module-level state, no function (D8: the ContextVars are not here)."""
from tests.architecture.application_guard.layout_rules import port_violations, real_tree
from tests.architecture.domain_guard.tree_builder import build_tree

GOOD = '''from abc import ABC, abstractmethod


class LLMOutboundPort(ABC):
    """Asks a model."""

    @abstractmethod
    def ask(self, request):
        raise NotImplementedError

    @abstractmethod
    def is_available(self) -> bool:
        """True when a provider is configured."""
        raise NotImplementedError
'''


def _found(source, path="ports/outbound/llm_port.py"):
    return port_violations(build_tree({path: source}))


def test_the_real_ports_are_abstract_only():
    assert port_violations(real_tree()) == []


def test_a_good_port_passes():
    assert _found(GOOD) == []


def test_a_port_may_extend_another_port():
    source = "from abc import abstractmethod\nfrom .a_port import APort\n\n\nclass BPort(APort):\n    @abstractmethod\n    def x(self):\n        ...\n"
    assert _found(source) == []


def test_a_method_that_is_not_abstract_is_found():
    source = GOOD.replace("    @abstractmethod\n    def is_available", "    def is_available")
    assert any("is_available is not abstract" in line for line in _found(source))


def test_a_class_that_is_not_an_abc_is_found():
    assert any("not an abstract class" in line for line in _found(GOOD.replace("(ABC)", "")))


def test_a_function_at_module_level_is_found():
    assert any("no function, no module-level state" in line for line in _found(GOOD + "\n\ndef helper():\n    return 1\n"))


def test_module_level_state_is_found():
    source = "import contextvars\n\n_watching = contextvars.ContextVar('x')\n" + GOOD
    assert any("no function, no module-level state" in line for line in _found(source))


def test_state_inside_a_class_is_found():
    assert any("not an abstract method" in line for line in _found(GOOD.replace(
        '"""Asks a model."""',
        "calls = []",
    )))


def test_a_file_outside_ports_is_not_checked_here():
    assert port_violations(build_tree({"tools/a.py": "def f():\n    return 1\n"})) == []
