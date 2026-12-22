"""What the tests of the scripts share: a copy of the configuration folders of the repository that a test may break, and the scripts loaded as modules."""
import importlib
import shutil
from pathlib import Path

from tests.support.assembly import ROOT
from tests.support.flat_resources import RESOURCES_VIEW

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
    """The folders the agent is made of, copied in the flat layout `resources/` had before the packs (not the code, not `.env`): `--root` of a script can point at it. The flat layout is
    still read by the scripts when the root has no `packs/` folder; the scripts over packs are T-15.8."""
    for folder in CONFIG_FOLDERS:
        shutil.copytree(RESOURCES_VIEW / folder, destination / "resources" / folder)
    (destination / "tests" / "manual").mkdir(parents=True)
    shutil.copy(
        ROOT / "tests" / "manual" / "profile_messages.json",
        destination / "tests" / "manual" / "profile_messages.json",
    )
    return destination


def script(name: str):
    return importlib.import_module(f"scripts.{name}")
