"""What the tests of the scripts share: a copy of the configuration folders of the repository that a test may break, and the scripts loaded as modules."""
import importlib
import shutil
from pathlib import Path

from tests.application.engine.assembly.helpers import ROOT

CONFIG_FOLDERS = (
    "profiles",
    "flows",
    "step_defs",
    "model_sets",
    "mcps",
    "prompts",
    "schema",
    "config",
)


def copy_of_repository(destination: Path) -> Path:
    """The folders the agent is made of, copied (not the code, not `.env`): `--root` of a script can point at it."""
    for folder in CONFIG_FOLDERS:
        shutil.copytree(ROOT / "resources" / folder, destination / "resources" / folder)
    (destination / "tests" / "manual").mkdir(parents=True)
    shutil.copy(
        ROOT / "tests" / "manual" / "profile_messages.json",
        destination / "tests" / "manual" / "profile_messages.json",
    )
    return destination


def script(name: str):
    return importlib.import_module(f"scripts.{name}")
