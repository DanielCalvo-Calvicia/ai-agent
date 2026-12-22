"""T-12.22: every script answers `--help` with what it does and changes nothing."""
import subprocess
import sys

import pytest

from tests.support.assembly import ROOT

SCRIPTS = [
    "check_agent",
    "check_docs",
    "check_layout",
    "describe_class_usage",
    "describe_layers",
    "make_pack_package",
    "model_tables",
    "move_layout",
    "run_profile",
    "split_schemas",
]


@pytest.mark.parametrize("name", SCRIPTS)
def test_a_script_prints_what_it_does_for_help_and_does_nothing_else(name):
    run = subprocess.run(
        [sys.executable, f"scripts/{name}.py", "--help"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert run.returncode == 0, run.stderr
    assert "python scripts/" in run.stdout or "scripts/" in run.stdout
    for line in run.stdout.splitlines():
        assert not line.startswith(("ok:", "differs:", "written:", "wrote ")), (name, line)
