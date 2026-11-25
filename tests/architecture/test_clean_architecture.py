"""T-10.2: the outer layers: composition_root -> infrastructure -> application -> domain, one way (ADR-021 D4).

An adapter of `infrastructure/` gets the domain classes it needs from `application/dtos` and never imports `domain/`; `application/` never imports an
adapter or the composition root; `domain/` never imports the application. The folders `infrastructure/` and `composition_root/` do not exist until
T-10.12; the real-folder test passes on an empty one and becomes meaningful as the adapters appear.
"""
from tests.architecture.application_guard.layout_rules import outer_violations, real_infrastructure_tree
from tests.architecture.application_guard.layout_rules import real_tree as real_application_tree
from tests.architecture.domain_guard.layout_rules import real_tree
from tests.architecture.domain_guard.tree_builder import build_tree


def test_the_real_layers_go_one_way():
    found = outer_violations(
        real_application_tree(),
        real_infrastructure_tree(),
        real_tree(),
    )
    assert found == []


def _found(application=None, infrastructure=None, domain=None):
    return outer_violations(
        build_tree(application or {}),
        build_tree(infrastructure or {}),
        build_tree(domain or {}),
    )


def test_an_adapter_may_use_the_ports_and_the_dtos():
    source = "from application.ports.outbound.llm_port import LLMOutboundPort\nfrom application.dtos.outbound.llm import Request\n"
    assert _found(infrastructure={"outbound/llm/a.py": source}) == []


def test_an_adapter_that_imports_the_domain_is_found():
    found = _found(infrastructure={"outbound/llm/a.py": "from domain.base_objects.llm.request.request import Request\n"})
    assert any("imports domain.base_objects" in line for line in found), found


def test_an_adapter_that_imports_something_else_of_the_application_is_found():
    for module in (
        "application.engine.session.session_service",
        "application.gateways.settings.agent_settings",
        "application.engine.steps.helpers.named_functions",
    ):
        found = _found(infrastructure={"outbound/a.py": f"import {module}\n"})
        assert any("only application.ports and application.dtos" in line for line in found), module


def test_an_adapter_that_imports_the_composition_root_or_old_is_found():
    assert _found(infrastructure={"a.py": "import composition_root.main\n"})
    assert _found(infrastructure={"a.py": "import old.application\n"})


def test_the_application_that_imports_an_adapter_is_found():
    for module in ("infrastructure.outbound.llm.vercel.adapter", "composition_root.main"):
        assert _found(application={"engine/session/a.py": f"import {module}\n"}), module


def test_the_domain_that_imports_the_application_is_found():
    assert _found(domain={"base_objects/user/a.py": "from application.ports.outbound.llm_port import X\n"})


def test_empty_trees_have_no_violation():
    assert _found() == []
