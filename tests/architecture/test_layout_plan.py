"""T-12.2: the plan of the three-module layout runs over the CURRENT files, before anything moves.

Every file of `domain/`, `application/` and `infrastructure/` has one new place and no two share one; the imports of the engine into the runtime are exactly the
four that T-12.11 and T-12.12 remove; the imports of the runtime and of the client that must go through a door are counted (80, T-12.15 to T-12.19). If a test
here fails after a change of code, the plan drifted: place the new file in `FILE_RULES` or `PREFIX_RULES`, run `scripts/check_layout.py` (T-12.3) and update the
tasks. The rules themselves are tried on small invented trees at the end.
"""
import pytest

from tests.architecture.layout_rules import (
    EXPECTED_FILES_WITHOUT_INIT,
    EXPECTED_REWIRE_IMPORTS,
    FILE_RULES,
    HARD,
    KNOWN_HARD_IMPORTS,
    REWIRE,
    findings_of_kind,
    hard_pairs,
    import_findings,
    judge_import,
    new_place_of,
    plan_findings,
    plan_of,
    sentences_of,
    without_init_files,
)


@pytest.fixture(scope="module")
def plan():
    return plan_findings()


def test_every_current_file_has_a_new_place(plan):
    places, uncovered, shared, findings = plan
    assert without_init_files(uncovered) == []


def test_the_only_files_without_a_place_are_the_init_files_of_folders_that_disappear(plan):
    places, uncovered, shared, findings = plan
    assert sorted(uncovered) == [
        "application/__init__.py",
        "application/dtos/__init__.py",
        "application/ports/__init__.py",
        "application/ports/inbound/__init__.py",
        "domain/__init__.py",
        "domain/base_objects/__init__.py",
        "infrastructure/__init__.py",
    ]


def test_no_two_current_files_share_a_new_place(plan):
    places, uncovered, shared, findings = plan
    assert shared == {}


def test_the_number_of_files_that_move_is_the_one_of_the_plan(plan):
    places, uncovered, shared, findings = plan
    assert len(without_init_files(places)) == EXPECTED_FILES_WITHOUT_INIT


def test_the_hard_imports_are_exactly_the_four_known_ones(plan):
    places, uncovered, shared, findings = plan
    found = hard_pairs(findings)
    assert found == KNOWN_HARD_IMPORTS, sentences_of(findings_of_kind(findings, HARD))


def test_the_imports_that_must_go_through_a_door_are_counted(plan):
    places, uncovered, shared, findings = plan
    rewire = findings_of_kind(findings, REWIRE)
    assert len(rewire) == EXPECTED_REWIRE_IMPORTS, sentences_of(rewire)


def test_every_new_place_is_inside_a_module_or_the_client(plan):
    places, uncovered, shared, findings = plan
    outside = []
    for old_path, new_path in places.items():
        if new_path.split("/")[0] not in ("engine", "session_runtime", "client_connection"):
            outside.append(new_path)
    assert outside == []


# ----------------------------------------------------------------------------------------------------------
# The rules, on invented paths
# ----------------------------------------------------------------------------------------------------------
def test_a_file_rule_beats_a_folder_rule():
    assert new_place_of("domain/base_objects/flow/flow.py") == "engine/domain/base_objects/flow/flow.py"
    assert new_place_of("domain/base_objects/flow/entities/flow_state.py") == (
        "session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py"
    )


def test_the_longest_folder_wins():
    assert new_place_of("domain/operations/assembly/check_step_names.py") == "engine/domain/operations/assembly/check_step_names.py"
    assert new_place_of("domain/operations/gesture/build_gesture.py") == "session_runtime/domain/operations/gesture/build_gesture.py"
    assert new_place_of("domain/base_objects/llm/response/response.py") == "session_runtime/domain/base_objects/default_response/response.py"
    assert new_place_of("domain/base_objects/llm/request/request.py") == "engine/domain/base_objects/llm/request/request.py"


def test_gateways_become_services_and_the_model_code_goes_to_the_runtime():
    assert new_place_of("application/gateways/files/prompt_reader.py") == "engine/application/services/files/prompt_reader.py"
    assert new_place_of("application/gateways/model/retry_wait.py") == "session_runtime/application/runtime/model/retry_wait.py"


def test_the_failure_rules_are_split_between_the_engine_and_the_runtime():
    assert new_place_of("domain/operations/failure/classify_failure.py").startswith("engine/")
    assert new_place_of("domain/operations/failure/retry_rules.py").startswith("session_runtime/")


def test_a_file_no_rule_covers_is_reported():
    places, uncovered, shared = plan_of(["domain/base_objects/user/user.py", "somewhere/else.py"])
    assert uncovered == ["somewhere/else.py"]
    assert "domain/base_objects/user/user.py" in places


def test_two_files_that_would_share_a_place_are_reported(monkeypatch):
    monkeypatch.setitem(FILE_RULES, "a/one.py", "engine/x.py")
    monkeypatch.setitem(FILE_RULES, "a/two.py", "engine/x.py")
    places, uncovered, shared = plan_of(["a/one.py", "a/two.py"])
    assert shared == {"engine/x.py": ["a/one.py", "a/two.py"]}


@pytest.mark.parametrize(
    "source, destination",
    [
        ("engine/domain/a.py", "session_runtime/domain/b.py"),
        ("engine/application/a.py", "client_connection/application/b.py"),
        ("session_runtime/application/a.py", "client_connection/application/b.py"),
        ("client_connection/application/a.py", "engine/domain/b.py"),
        ("engine/domain/a.py", "engine/application/b.py"),
        ("session_runtime/domain/a.py", "session_runtime/application/b.py"),
        ("engine/application/a.py", "engine/infrastructure/b.py"),
    ],
)
def test_an_import_against_the_module_rule_is_hard(source, destination):
    verdict = judge_import(source, destination)
    assert verdict is not None
    assert verdict[0] == HARD


@pytest.mark.parametrize(
    "source, destination",
    [
        ("session_runtime/application/runtime/a.py", "engine/application/services/b.py"),
        ("session_runtime/application/runtime/a.py", "engine/application/ports/outbound/b.py"),
        ("session_runtime/application/ports/outbound/a.py", "engine/application/services/b.py"),
        (
            "client_connection/infrastructure/inbound/http/a.py",
            "session_runtime/application/ports/inbound/b.py",
        ),
        ("client_connection/application/a.py", "session_runtime/application/runtime/b.py"),
    ],
)
def test_an_import_that_skips_a_door_is_to_rewire(source, destination):
    verdict = judge_import(source, destination)
    assert verdict is not None
    assert verdict[0] == REWIRE


@pytest.mark.parametrize(
    "source, destination",
    [
        ("session_runtime/domain/a.py", "engine/domain/b.py"),
        ("session_runtime/application/runtime/a.py", "engine/domain/b.py"),
        (
            "session_runtime/infrastructure/outbound/engine_link/a.py",
            "engine/infrastructure/inbound/session_runtime_link/b.py",
        ),
        ("session_runtime/application/ports/outbound/a.py", "engine/application/dtos/inbound/b.py"),
        (
            "session_runtime/application/mappers/outbound/a.py",
            "engine/application/dtos/inbound/b.py",
        ),
        (
            "client_connection/infrastructure/outbound/session_runtime_link/a.py",
            "session_runtime/infrastructure/inbound/client_link/b.py",
        ),
        (
            "client_connection/application/mappers/inbound/a.py",
            "session_runtime/application/dtos/inbound/b.py",
        ),
        ("engine/application/services/a.py", "engine/domain/b.py"),
        ("engine/infrastructure/outbound/a.py", "engine/application/ports/b.py"),
    ],
)
def test_an_import_the_rule_allows_is_not_a_finding(source, destination):
    assert judge_import(source, destination) is None


def test_import_findings_read_the_names_a_file_imports():
    texts = {
        "engine/application/a.py": "from session_runtime.domain.b import Thing\n",
        "session_runtime/domain/b.py": "class Thing:\n    pass\n",
    }
    module_paths = {
        "session_runtime.domain.b": "session_runtime/domain/b.py",
        "session_runtime.domain.b.Thing": "session_runtime/domain/b.py",
    }
    found = import_findings(texts, module_paths)
    assert found == {(
        HARD,
        "engine imports session_runtime",
        "engine/application/a.py",
        "session_runtime/domain/b.py",
    )}


def test_an_init_file_is_not_a_source_of_findings():
    texts = {"engine/application/__init__.py": "from session_runtime.domain.b import Thing\n"}
    module_paths = {"session_runtime.domain.b": "session_runtime/domain/b.py"}
    assert import_findings(texts, module_paths) == set()
