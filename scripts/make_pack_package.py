"""
Turns a pack folder into the skeleton of a pack repository, ready to be a pip package (ADR-025, T-15.10).

    python scripts/make_pack_package.py packs/dynamics --out ../skeletons        writes ../skeletons/ai-agent-resource-dynamics/
    python scripts/make_pack_package.py packs/robot --out <dir> --version 1.2.0  another version (default 0.1.0)

The skeleton has `pyproject.toml` (the package data and the entry point of the group `ai_agent.packs`), the Python package `ai_agent_resource_<pack>/` with a COPY of the pack's
files inside, a `README.md` and the workflow `.github/workflows/check.yml` that checks the pack with `scripts/check_agent.py`. It refuses the pack `default` (it is part of this
project and never a package), a folder that is not a valid pack and an output folder that already exists. It creates the files only: the maintainer makes the repository, the tag
(`vMAJOR.MINOR.PATCH`) and the secrets. Nothing is installed, nothing is sent anywhere, and the pack folder is not changed.
"""
import os
import shutil
import sys
from typing import List

sys.path.insert(
    0,
    os.path.abspath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..",
    )),
)
from scripts.script_paths import ScriptPaths  # noqa: E402

PROJECT_ROOT = ScriptPaths.install()

from engine.application.dtos.outbound.packs import DEFAULT_PACK, InvalidValue, PackName  # noqa: E402

PYPROJECT = """[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "ai-agent-resource-{pack}"
version = "{version}"
description = "The pack `{pack}` of ai-agent: flows, steps, profiles, prompts and schemas, installed as a package"
requires-python = ">=3.12"

[project.entry-points."ai_agent.packs"]
{pack} = "{package}"

[tool.setuptools.packages.find]
include = ["{package}*"]

[tool.setuptools.package-data]
"{package}" = ["**/*.json", "**/*.txt", "**/*.md"]
"""

README = """# ai-agent-resource-{pack}

The pack `{pack}` of ai-agent (ADR-025): its profiles are named `{pack}-<profile>`. The files of the pack are in `{package}/`, with the layout of `resources/`
(`profiles/ flows/ step_defs/ model_sets/ mcps/ prompts/ schema/ config/state_fields.json`) and a `pack.json` that lists the environment variables the pack needs.

Install it from the git tag in the `requirements.txt` of ai-agent (a restart is needed; a package is read-only for the admin routes):

    ai-agent-resource-{pack} @ git+https://github.com/<owner>/ai-agent-resource-{pack}.git@v{version}

For a private repository the line carries the variable of a read-only token (`${{PACK_TOKEN_{token_name}}}`); never write a token in the file.

Develop it with `pip install -e .` in the environment of ai-agent, and check it with `python scripts/check_agent.py` there. Versions are the tags `vMAJOR.MINOR.PATCH`.
"""

WORKFLOW = """name: check
on:
  push:
  pull_request:

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          path: pack
      - uses: actions/checkout@v4
        with:
          repository: ${{{{ vars.AI_AGENT_REPOSITORY }}}}
          token: ${{{{ secrets.AI_AGENT_READ_TOKEN }}}}
          path: ai-agent
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -r ai-agent/requirements.txt
      - name: put the pack next to the pack `default` and check them
        run: |
          mkdir -p "$RUNNER_TEMP/packs"
          cp -r ai-agent/packs/default "$RUNNER_TEMP/packs/default"
          cp -r pack/{package} "$RUNNER_TEMP/packs/{pack}"
          cd ai-agent
          AI_AGENT_PACKS_DIR="$RUNNER_TEMP/packs" python scripts/check_agent.py
"""


def skeleton_of(pack_folder: str, out_folder: str, version: str) -> str:
    """Writes the skeleton and returns its folder; raises `ValueError` with the reason when the pack or the output cannot be used."""
    pack = os.path.basename(os.path.abspath(pack_folder))
    try:
        PackName(pack)
    except InvalidValue as error:
        raise ValueError(f"{pack!r} is not a valid pack name: {error}") from None
    if pack == DEFAULT_PACK:
        raise ValueError(f"the pack {DEFAULT_PACK!r} is part of this project and is never a package")
    if not os.path.isdir(os.path.join(pack_folder, "profiles")):
        raise ValueError(f"{pack_folder!r} is not a pack: it has no profiles/ folder")
    package = f"ai_agent_resource_{pack}"
    repository = os.path.join(
        out_folder,
        f"ai-agent-resource-{pack}",
    )
    if os.path.exists(repository):
        raise ValueError(f"{repository!r} already exists: nothing was written")
    shutil.copytree(
        pack_folder,
        os.path.join(
            repository,
            package,
        ),
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    values = {
        "pack": pack,
        "package": package,
        "version": version,
        "token_name": pack.upper(),
    }
    files = {
        "pyproject.toml": PYPROJECT,
        "README.md": README,
        os.path.join(".github", "workflows", "check.yml"): WORKFLOW,
        os.path.join(package, "__init__.py"): "",
    }
    for relative, template in files.items():
        path = os.path.join(
            repository,
            relative,
        )
        os.makedirs(
            os.path.dirname(path),
            exist_ok=True,
        )
        with open(path, "w", encoding="utf-8", newline="\n") as file:
            file.write(template.format(**values))
    return repository


def main(argv: List[str]) -> int:
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    names = []
    for position, argument in enumerate(argv):
        if argument.startswith("--") or (position > 0 and argv[position - 1] in (
            "--out",
            "--version",
        )):
            continue
        names.append(argument)
    if len(names) != 1 or "--out" not in argv or argv.index("--out") + 1 >= len(argv):
        print(__doc__)
        return 2
    version = "0.1.0"
    if "--version" in argv and argv.index("--version") + 1 < len(argv):
        version = argv[argv.index("--version") + 1]
    try:
        repository = skeleton_of(
            names[0],
            argv[argv.index("--out") + 1],
            version,
        )
    except ValueError as error:
        print(f"error: {error}")
        return 1
    print(f"skeleton written: {repository}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
