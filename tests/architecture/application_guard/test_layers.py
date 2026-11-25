"""T-10.2, T-11: the dependencies inside `application/` go one way (the units of `application.md`: dtos, ports, mappers, `gateways/*`, `engine/*`)."""
import pytest

from tests.architecture.application_guard.layout_rules import ALLOWED_IMPORTS, LAYER, PACKAGES, layer_violations, real_tree
from tests.architecture.domain_guard.tree_builder import build_tree


def test_the_real_application_respects_the_layers():
    assert layer_violations(real_tree()) == []


def test_the_table_has_the_seventeen_units_and_imports_only_lower_layers():
    assert len(PACKAGES) == 17 and set(ALLOWED_IMPORTS) == set(LAYER)
    for node, allowed in ALLOWED_IMPORTS.items():
        for target in allowed:
            assert LAYER[target] < LAYER[node], f"{node} (layer {LAYER[node]}) may not import {target} (layer {LAYER[target]})"


def test_two_units_of_the_same_layer_never_import_each_other():
    for layer in set(LAYER.values()):
        same = [name for name, number in LAYER.items() if number == layer]
        for name in same:
            assert not (ALLOWED_IMPORTS[name] & set(same))


def test_a_gateway_never_imports_the_engine():
    for node, allowed in ALLOWED_IMPORTS.items():
        if node.startswith("gateways/"):
            assert not [target for target in allowed if target.startswith("engine/")], node


def test_the_session_unit_is_the_top_of_the_engine_and_nothing_imports_it():
    for node, allowed in ALLOWED_IMPORTS.items():
        assert "engine/session" not in allowed, node


def _found(files):
    return layer_violations(build_tree(files))


# Cases: going down, its own unit by a relative import, and the domain with the standard library are accepted.
@pytest.mark.parametrize(
    "path, source",
    [
        (
            "engine/session/a.py",
            "from application.engine.profile.profile_runner import ProfileRunner\n",
        ),
        (
            "engine/steps/a.py",
            "from application.engine.llm.step_caller import StepCaller\nfrom application.gateways.tools.scoped_tools import ScopedTools\n",
        ),
        ("ports/outbound/a_port.py", "from application.dtos.outbound.llm import Request\n"),
        (
            "engine/flow/a.py",
            "from .b import thing\n",
        ),
        ("engine/flow/a.py", "from application.engine.flow.b import thing\n"),
        (
            "mappers/a.py",
            "from domain.base_objects.flow.flow import Flow\nimport json\n",
        ),
        ("engine/profile/a.py", "from application.engine.flow.flow_runner import FlowRunner\n"),
        (
            "gateways/model/a.py",
            "from application.gateways.settings.agent_settings import AgentSettings\n",
        ),
    ],
)
def test_a_correct_import_is_accepted(path, source):
    assert _found({path: source}) == []


@pytest.mark.parametrize(
    "path, source, message",
    [
        (
            "dtos/inbound/a_dto.py",
            "from application.ports.outbound.llm_port import LLMOutboundPort\n",
            "dtos must not import ports",
        ),
        (
            "ports/outbound/a_port.py",
            "from application.gateways.settings.agent_settings import AgentSettings\n",
            "ports must not import gateways/settings",
        ),
        (
            "gateways/settings/a.py",
            "from application.engine.messages.messages import X\n",
            "gateways/settings must not import engine/messages",
        ),
        (
            "engine/messages/a.py",
            "from application.gateways.settings.agent_settings import AgentSettings\n",
            "engine/messages must not import gateways/settings",
        ),
        (
            "gateways/tools/a.py",
            "from application.engine.metrics.message_metrics import MessageMetrics\n",
            "gateways/tools must not import engine/metrics",
        ),
        (
            "gateways/model/a.py",
            "from application.engine.metrics.call_recorder import CallRecorder\n",
            "gateways/model must not import engine/metrics",
        ),
        (
            "gateways/files/a.py",
            "from application.engine.steps.helpers.named_functions import named_function\n",
            "gateways/files must not import engine/steps",
        ),
        (
            "gateways/usage/a.py",
            "from application.engine.session.session_service import SessionService\n",
            "gateways/usage must not import engine/session",
        ),
        (
            "engine/metrics/a.py",
            "from application.gateways.tools.scoped_tools import ScopedTools\n",
            "engine/metrics must not import gateways/tools",
        ),
        (
            "engine/llm/a.py",
            "from application.engine.steps.helpers.named_functions import named_function\n",
            "engine/llm must not import engine/steps",
        ),
        (
            "engine/steps/a.py",
            "from application.engine.flow.flow_runner import FlowRunner\n",
            "engine/steps must not import engine/flow",
        ),
        (
            "engine/flow/a.py",
            "from application.engine.assembly.agent_assembler import AgentAssembler\n",
            "engine/flow must not import engine/assembly",
        ),
        (
            "engine/assembly/a.py",
            "from application.engine.flow.flow_runner import FlowRunner\n",
            "engine/assembly must not import engine/flow",
        ),
        (
            "engine/assembly/a.py",
            "from application.engine.llm.step_caller import StepCaller\n",
            "engine/assembly must not import engine/llm",
        ),
        (
            "engine/profile/a.py",
            "from application.engine.session.session_service import SessionService\n",
            "engine/profile must not import engine/session",
        ),
        (
            "engine/session/a.py",
            "from application.engine.assembly.agent_assembler import AgentAssembler\n",
            "engine/session must not import engine/assembly",
        ),
    ],
)
def test_an_upward_or_sideways_import_is_found(path, source, message):
    found = _found({path: source})
    assert any(message in line for line in found), found


def test_a_relative_import_out_of_the_unit_is_resolved():
    found = _found({"engine/steps/code/a.py": "from ....engine.session import session_service\n"})
    assert any("engine/steps must not import engine/session" in line for line in found), found


def test_an_import_of_a_name_that_is_not_a_unit_is_found():
    found = _found({
        "engine/steps/a.py": "from application.nothing.x import Y\n",
        "engine/steps/b.py": "import application\n",
    })
    assert sum("not a unit of the layout" in line for line in found) == 2, found


def test_a_file_in_a_folder_that_is_not_a_unit_is_found():
    assert any("not a unit of the layout" in line for line in _found({"other/a.py": "x = 1\n"}))
    assert any("not a unit of the layout" in line for line in _found({"engine/other/a.py": "x = 1\n"}))


def test_a_file_that_cannot_be_parsed_is_reported_not_crashed():
    assert any("cannot be parsed" in line for line in _found({"engine/steps/a.py": "def (:\n"}))
