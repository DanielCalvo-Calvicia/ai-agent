"""T-12.2: the module rule over the REAL tree `engine/`, `session_runtime/` and `client_connection/` (PR-006 section 1).

The tree does not exist until T-12.4 creates `engine/`, so the real-tree tests are skipped with the name of the task that makes them meaningful:

- from T-12.4 the tests run over what exists, but the hard check only counts once the old folders are gone (T-12.8 removes `domain/`, `application/`, `infrastructure/`);
- the check of the imports that skip a door (REWIRE) counts from T-12.19, when the client reaches the runtime through its own link.

The rule itself is proved on small invented trees, so it is tested today.
"""
import pytest

from tests.architecture.layout_rules import (
    HARD,
    KNOWN_HARD_IMPORTS,
    LEGACY_FOLDERS,
    PROJECT_ROOT,
    REWIRE,
    findings_of_kind,
    hard_pairs,
    import_findings,
    real_tree_findings,
    sentences_of,
)

THE_OLD_FOLDERS_ARE_GONE = not any((PROJECT_ROOT / folder).is_dir() for folder in LEGACY_FOLDERS)
THE_CLIENT_LINK_EXISTS = (PROJECT_ROOT / "client_connection" / "infrastructure" / "outbound" / "session_runtime_link").is_dir()


@pytest.mark.skipif(
    not THE_OLD_FOLDERS_ARE_GONE,
    reason="T-12.8 removes domain/, application/ and infrastructure/; until then the modules are half built (done 2026-11-24)",
)
def test_no_import_of_the_real_tree_breaks_the_module_rule_except_the_expected_ones():
    """The expected ones (`KNOWN_HARD_IMPORTS`) are removed by T-12.11 and T-12.12; the task that removes the last one empties the set and this test becomes `== []`."""
    findings = real_tree_findings()
    hard = findings_of_kind(findings, HARD)
    assert hard_pairs(findings) == KNOWN_HARD_IMPORTS, sentences_of(hard)


@pytest.mark.skipif(
    not THE_CLIENT_LINK_EXISTS,
    reason="T-12.19 creates the link between client_connection and session_runtime",
)
def test_every_import_between_modules_goes_through_a_door():
    findings = real_tree_findings()
    skipped_doors = findings_of_kind(findings, REWIRE)
    assert skipped_doors == [], sentences_of(skipped_doors)


# ----------------------------------------------------------------------------------------------------------
# The rule, on invented trees
# ----------------------------------------------------------------------------------------------------------
def _findings(texts):
    module_paths = {}
    for path in texts:
        module_paths[path[: -len(".py")].replace("/", ".")] = path
    return import_findings(texts, module_paths)


def test_a_tree_that_respects_the_rule_has_no_finding():
    texts = {
        "engine/domain/base_objects/step/step.py": "class Step:\n    pass\n",
        "session_runtime/domain/base_objects/flow_run/flow_state.py": "from engine.domain.base_objects.step.step import Step\n",
        "session_runtime/application/ports/outbound/model_port.py": (
            "from engine.application.dtos.inbound.model_call.model_call_request_dto import ModelCallRequestDTO\n"
        ),
        "engine/application/dtos/inbound/model_call/model_call_request_dto.py": "class ModelCallRequestDTO:\n    pass\n",
        "client_connection/infrastructure/outbound/session_runtime_link/session_runtime_adapter.py": (
            "from session_runtime.infrastructure.inbound.client_link.session_adapter import SessionLinkAdapter\n"
        ),
        "session_runtime/infrastructure/inbound/client_link/session_adapter.py": "class SessionLinkAdapter:\n    pass\n",
    }
    assert _findings(texts) == set()


def test_the_engine_that_imports_the_runtime_is_a_hard_finding():
    texts = {
        "engine/application/services/a.py": "import session_runtime.application.runtime.b\n",
        "session_runtime/application/runtime/b.py": "",
    }
    kinds = {finding[0] for finding in _findings(texts)}
    assert kinds == {HARD}


def test_the_client_that_imports_the_engine_is_a_hard_finding():
    texts = {
        "client_connection/application/a.py": "import engine.domain.b\n",
        "engine/domain/b.py": "",
    }
    kinds = {finding[0] for finding in _findings(texts)}
    assert kinds == {HARD}


def test_the_runtime_that_uses_an_engine_service_without_a_door_is_to_rewire():
    texts = {
        "session_runtime/application/runtime/a.py": "from engine.application.services.settings.agent_settings import AgentSettings\n",
        "engine/application/services/settings/agent_settings.py": "class AgentSettings:\n    pass\n",
    }
    kinds = {finding[0] for finding in _findings(texts)}
    assert kinds == {REWIRE}


def test_the_domain_that_imports_its_own_application_is_a_hard_finding():
    texts = {
        "session_runtime/domain/a.py": "import session_runtime.application.b\n",
        "session_runtime/application/b.py": "",
    }
    kinds = {finding[0] for finding in _findings(texts)}
    assert kinds == {HARD}


def test_a_name_that_is_not_a_file_of_the_tree_is_ignored():
    texts = {"engine/application/a.py": "import json\nimport shared_logging\n"}
    assert _findings(texts) == set()
