"""T-10.2: `application/` touches the outside world only through a port (D3): no file, variable, clock, sleep, id, random number or network."""
import pytest

from tests.architecture.application_guard.layout_rules import purity_violations, real_tree
from tests.architecture.domain_guard.tree_builder import build_tree


def _found(source, path="tools/a.py"):
    return purity_violations(build_tree({path: source}))


def test_the_real_application_is_pure():
    assert purity_violations(real_tree()) == []


@pytest.mark.parametrize(
    "source",
    [
        "import json\nimport re\nimport threading\nimport contextvars\nfrom concurrent.futures import ThreadPoolExecutor\n",
        "from dataclasses import dataclass\nfrom typing import List\nfrom abc import ABC\n",
        "from domain.base_objects.flow.flow import Flow\nfrom application.gateways.settings.agent_settings import AgentSettings\n",
        "from shared_logging import get_logger\n",
        "from __future__ import annotations\n",
    ],
)
def test_what_is_allowed_passes(source):
    assert _found(source) == []


@pytest.mark.parametrize(
    "module",
    [
        "os",
        "sys",
        "time",
        "datetime",
        "uuid",
        "random",
        "pathlib",
        "shutil",
        "subprocess",
        "socket",
        "http.client",
        "urllib.request",
        "requests",
        "httpx",
        "aiohttp",
        "logging",
        "ai_sdk",
        "mcp",
        "langfuse",
        "fastapi",
        "anyio",
        "dotenv",
        "infrastructure.outbound.llm",
        "composition_root.main",
        "old.application",
    ],
)
def test_a_forbidden_import_is_found(module):
    assert any(f"imports {module}" in line for line in _found(f"import {module}\n")), module
    assert any("imports" in line for line in _found(f"from {module} import x\n"))


def test_a_third_party_library_that_is_not_allowed_is_found():
    assert any("not the standard library" in line for line in _found("import numpy\n"))


def test_pydantic_is_for_the_inbound_dtos_only():
    assert _found("from pydantic import BaseModel\n", "dtos/inbound/a_dto.py") == []
    assert any("pydantic is for dtos/inbound" in line for line in _found("from pydantic import BaseModel\n"))
    assert any("pydantic is for dtos/inbound" in line for line in _found(
        "from pydantic import BaseModel\n",
        "dtos/outbound/a.py",
    ))


def test_the_random_port_may_name_the_type_random():
    source = "import random\nfrom abc import ABC\n"
    assert _found(source, "ports/outbound/random_port.py") == []
    assert any("imports random" in line for line in _found(source, "ports/outbound/other_port.py"))


@pytest.mark.parametrize("call", ["open('f')", "print('x')", "input()", "exec('x')", "eval('1')"])
def test_a_forbidden_call_is_found(call):
    assert any("calls" in line for line in _found(f"x = {call}\n"))


@pytest.mark.parametrize("use", ["settings.environ", "settings.getenv('A')", "x.chdir('/')"])
def test_a_forbidden_attribute_is_found(use):
    assert any("uses ." in line for line in _found(f"y = {use}\n"))


def test_the_methods_of_the_ports_may_be_used_even_when_a_module_has_the_same_name():
    source = "class A:\n    def f(self, clock, resources):\n        clock.sleep(1)\n        return resources.read_text('x')\n"
    assert _found(source) == []


def test_the_module_that_owns_those_names_cannot_be_imported_at_all():
    assert any("imports time" in line for line in _found("import time\n"))
    assert any("imports pathlib" in line for line in _found("from pathlib import Path\n"))


def test_the_clock_port_and_the_request_dto_may_name_the_types_they_use():
    clock, uuid = "from datetime import datetime\n", "from uuid import UUID\n"
    assert _found(clock, "ports/outbound/clock_port.py") == []
    assert _found(clock + uuid, "dtos/inbound/base_request_dto.py") == []
    assert any("imports datetime" in line for line in _found(clock, "ports/outbound/other_port.py"))
    assert any("imports uuid" in line for line in _found(uuid, "dtos/inbound/other_dto.py"))
