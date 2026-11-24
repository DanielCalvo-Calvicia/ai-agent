"""Shared setup of the tests of the new code (T-09.13).

Only what the domain tests need: nothing about the environment, the configuration source or `old/`. The domain imports
nothing outside itself, so there is nothing to install here. The tests of the previous code are in `old/tests/` as a
reference of behaviours to preserve; they are not collected (`old/` has no importable package) and never imported.
"""

# T-10.3: `shared_logging` is not installed in the `windows` venv (nothing is installed on purpose); the application imports it, so the tests read it from
# the wheel that ships in `vendor/` (a pure-Python wheel is a zip Python can import from). Nothing happens when it is installed.
import importlib.util
import sys
from pathlib import Path

if importlib.util.find_spec("shared_logging") is None:
    _wheel = next(
        iter(sorted((Path(__file__).resolve().parents[1] / "vendor").glob("shared_logging-*.whl"))),
        None,
    )
    if _wheel is not None:
        sys.path.append(str(_wheel))
