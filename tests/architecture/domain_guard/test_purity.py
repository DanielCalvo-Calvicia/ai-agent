"""T-09.2: the domain is data and pure rules: no I/O, no environment, no logging, no clock, no other layer of the project.

The first test reads the real `domain/` (it passes while it is empty); the rest check each forbidden thing in a file of a small
domain built in a temporary folder, and that what is allowed (dataclasses, typing, enums, regular expressions, hashing) is not
refused.
"""
import pytest

from tests.architecture.domain_guard.layout_rules import PURITY_EXCEPTIONS, DomainTree, purity_violations, real_tree
from tests.architecture.domain_guard.tree_builder import build_tree

FILE = "base_objects/user/helpers/rule.py"


def _found(source, path=FILE):
    return purity_violations(build_tree({path: source}))


def test_the_real_domain_is_pure():
    assert purity_violations(real_tree()) == []


def test_an_absent_domain_has_no_violation():
    assert purity_violations(DomainTree({})) == []


@pytest.mark.parametrize(
    "source",
    [
        "import re\nimport json\nimport hashlib\nimport hmac\nimport math\nimport copy\n",
        "from dataclasses import dataclass, field\nfrom enum import Enum\nfrom typing import List, Optional\n",
        "from abc import ABC\nfrom collections import OrderedDict\nfrom functools import lru_cache\nimport datetime\n",
        "from . import sibling\nfrom .sibling import thing\n",
        "from domain.base_objects._shared.errors.domain_error import DomainError\n",
        "value = ' '.join(['a', 'b']).strip()\n",
    ],
)
def test_what_a_pure_rule_needs_is_accepted(source):
    assert _found(source) == []


@pytest.mark.parametrize(
    "source, message",
    [
        ("import os\n", "imports os"),
        ("from os import environ\n", "imports os"),
        ("import os.path\n", "imports os"),
        ("import logging\n", "imports logging"),
        ("from shared_logging import get_logger\n", "imports shared_logging"),
        (
            "from application.engine.session.session_service import SessionService\n",
            "imports application",
        ),
        ("import infrastructure.outbound.llm\n", "imports infrastructure"),
        ("from composition_root import main\n", "imports composition_root"),
        ("from old.domain.entities import x\n", "imports old"),
        ("import old\n", "imports old"),
        ("import time\n", "imports time"),
        ("from pathlib import Path\n", "imports pathlib"),
        ("import random\n", "imports random"),
        ("import requests\n", "imports requests"),
        ("import httpx\n", "imports httpx"),
        ("import urllib.request\n", "imports urllib"),
        ("import socket\n", "imports socket"),
        ("import subprocess\n", "imports subprocess"),
        ("import shutil\n", "imports shutil"),
        ("data = open('file.txt').read()\n", "calls open()"),
        ("print('hello')\n", "calls print()"),
        ("answer = input()\n", "calls input()"),
        ("eval('1 + 1')\n", "calls eval()"),
        ("exec('x = 1')\n", "calls exec()"),
        ("thing.sleep(1)\n", "uses .sleep"),
        ("value = thing.environ\n", "uses .environ"),
        ("value = thing.getenv('A')\n", "uses .getenv"),
        ("text = path.read_text()\n", "uses .read_text"),
        ("path.write_text('x')\n", "uses .write_text"),
        ("data = path.read_bytes()\n", "uses .read_bytes"),
    ],
)
def test_a_forbidden_thing_is_found(source, message):
    found = _found(source)
    assert any(message in violation for violation in found), found


def test_the_file_is_named_in_the_violation():
    found = _found("import os\n")
    assert found and found[0].startswith(FILE + ":")


def test_a_file_that_cannot_be_parsed_is_reported_not_skipped():
    found = _found("def broken(:\n")
    assert any("cannot be parsed" in violation for violation in found), found


def test_the_exceptions_name_each_file_and_each_module():
    assert PURITY_EXCEPTIONS == {("operations/gesture/build_gesture.py", "random")}


def test_the_gesture_builder_may_import_random_and_nothing_else_may():
    assert _found("import random\n", path="operations/gesture/build_gesture.py") == []
    assert any("imports random" in violation for violation in _found(
        "import random\n",
        path="operations/gesture/another.py",
    ))
    assert any("imports time" in violation for violation in _found(
        "import time\n",
        path="operations/gesture/build_gesture.py",
    ))


def test_every_file_of_the_domain_is_scanned_including_operations_and_init():
    tree = build_tree({
        "base_objects/user/__init__.py": "import os\n",
        "operations/failure/rule.py": "import logging\n",
    })
    found = purity_violations(tree)
    assert any("base_objects/user/__init__.py" in violation for violation in found) and any("operations/failure/rule.py" in violation for violation in found)
