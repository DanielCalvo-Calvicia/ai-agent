"""T-09.2: the dependencies of the domain go one way (the layers of docs/tasks/T-09_domain-base-objects/domain-layout.md).

The first tests read the real `domain/`; they pass on an empty one and become meaningful as the objects appear. The rest
build a small domain in a temporary folder and check that each kind of wrong import is found.
"""
import pytest

from tests.architecture.domain_guard.layout_rules import ALLOWED_IMPORTS, LAYER, DomainTree, layer_violations, real_tree
from tests.architecture.domain_guard.tree_builder import build_tree


def test_the_real_domain_respects_the_layers():
    assert layer_violations(real_tree()) == []


def test_every_node_of_the_table_has_a_layer_and_imports_only_lower_layers():
    assert set(ALLOWED_IMPORTS) == set(LAYER)
    for node, allowed in ALLOWED_IMPORTS.items():
        for target in allowed:
            assert LAYER[target] < LAYER[node], f"{node} (layer {LAYER[node]}) may not import {target} (layer {LAYER[target]})"


def _found(files):
    return layer_violations(build_tree(files))


def test_an_empty_domain_has_no_violation():
    assert _found({}) == []
    assert layer_violations(DomainTree({})) == []


@pytest.mark.parametrize(
    "path, source",
    [
        # down
        (
            "base_objects/profile/helpers/rule.py",
            "from domain.base_objects.flow.flow import Flow\n",
        ),
        (
            "base_objects/flow/helpers/rule.py",
            "from domain.base_objects.llm.response.user_goal.user_goal import UserGoal\n",
        ),
        (
            "base_objects/session/helpers/rule.py",
            "from domain.base_objects.profile.profile import Profile\n",
        ),
        (
            "base_objects/llm/request/helpers/rule.py",
            "from domain.base_objects.llm._shared.intent.intent import Intent\n",
        ),
        # its own object, relative
        (
            "base_objects/flow/helpers/rule.py",
            "from ..entities.flow_state import FlowState\n",
        ),
        # not the domain
        (
            "base_objects/flow/helpers/rule.py",
            "import json\nfrom dataclasses import dataclass\n",
        ),
        # operations may use any
        (
            "operations/failure/rule.py",
            "from domain.base_objects.step.step import Step\n",
        ),
        (
            "operations/failure/rule.py",
            "from domain.base_objects.llm.response.action.action import Action\n",
        ),
        # its own folder
        (
            "operations/failure/rule.py",
            "from .other import thing\n",
        ),
    ],
)
def test_a_correct_import_is_accepted(path, source):
    assert _found({path: source}) == []


@pytest.mark.parametrize(
    "path, source, message",
    [
        (
            "base_objects/flow/helpers/rule.py",
            "from domain.base_objects.profile.profile import Profile\n",
            "flow must not import profile",
        ),
        (
            "base_objects/step/helpers/rule.py",
            "from domain.base_objects.flow.flow import Flow\n",
            "step must not import flow",
        ),
        (
            "base_objects/prompt/helpers/rule.py",
            "from domain.base_objects.step.step import Step\n",
            "prompt must not import step",
        ),
        (
            "base_objects/_shared/helpers/rule.py",
            "from domain.base_objects.user.user import User\n",
            "_shared must not import user",
        ),
        (
            "base_objects/user/helpers/rule.py",
            "from domain.base_objects.movement.movement import Movement\n",
            "user must not import movement",
        ),
        (
            "base_objects/profile/helpers/rule.py",
            "from domain.base_objects.session.session import Session\n",
            "profile must not import session",
        ),
        (
            "base_objects/agent_configuration/helpers/rule.py",
            "from domain.base_objects.session.session import Session\n",
            "agent_configuration must not import session",
        ),
        (
            "base_objects/llm/request/helpers/rule.py",
            "from domain.base_objects.llm.response.response import Response\n",
            "llm/request must not import llm/response",
        ),
        (
            "base_objects/llm/response/helpers/rule.py",
            "from domain.base_objects.llm.request.request import Request\n",
            "llm/response must not import llm/request",
        ),
        (
            "base_objects/model_set/helpers/rule.py",
            "from domain.base_objects.mcp.mcp import McpServer\n",
            "model_set must not import mcp",
        ),
        (
            "base_objects/llm/_shared/helpers/rule.py",
            "from domain.base_objects.llm.request.request import Request\n",
            "llm/_shared must not import llm/request",
        ),
    ],
)
def test_an_upward_or_sideways_import_is_found(path, source, message):
    found = _found({path: source})
    assert any(message in violation for violation in found), found


def test_a_relative_import_that_leaves_the_object_is_resolved_and_found():
    found = _found({"base_objects/flow/helpers/rule.py": "from ...profile.profile import Profile\n"})
    assert any("flow must not import profile" in violation for violation in found), found


def test_importing_the_package_of_base_objects_by_name_is_found():
    found = _found({"base_objects/flow/helpers/rule.py": "from domain.base_objects import profile\n"})
    assert any("flow must not import profile" in violation for violation in found), found


def test_a_base_object_must_not_import_operations():
    found = _found({"base_objects/flow/helpers/rule.py": "from domain.operations.failure.classify import classify\n"})
    assert any("nothing imports operations" in violation for violation in found), found


def test_an_operation_must_not_import_another_operations_folder():
    found = _found({"operations/failure/rule.py": "from domain.operations.metrics.total_by import total_by\n"})
    assert any("another operations folder" in violation for violation in found), found


def test_an_import_of_the_old_layout_is_found():
    found = _found({"base_objects/flow/helpers/rule.py": "from domain.entities.llm_response.response import Response\n"})
    assert any("not part of the layout" in violation for violation in found), found


def test_importing_the_whole_base_objects_package_is_found():
    found = _found({"base_objects/flow/helpers/rule.py": "import domain.base_objects\n"})
    assert any("concrete base object" in violation for violation in found), found


def test_a_folder_that_is_not_a_base_object_is_found():
    found = _found({"base_objects/widgets/rule.py": "x = 1\n"})
    assert any("widgets is not a base object" in violation for violation in found), found


def test_a_file_that_cannot_be_parsed_is_reported_not_skipped():
    found = _found({"base_objects/user/helpers/rule.py": "def broken(:\n"})
    assert any("cannot be parsed" in violation for violation in found), found
