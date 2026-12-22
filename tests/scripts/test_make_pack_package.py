"""T-15.10: `scripts/make_pack_package.py` turns a pack folder into the skeleton of a pack repository, and the skeleton is a real package: its entry point is found."""
import shutil

import pytest

from engine.application.assembly.pack_assembler import PackAssembler
from engine.infrastructure.outbound.config.installed_pack_finder import InstalledPackFinder
from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource
from composition_root.containers.session_runtime.known_names_container import known_names
from tests.scripts.helpers import script
from tests.support.assembly import ROOT
from tests.support.fakes import FakeSettings

make_pack_package = script("make_pack_package")


def test_the_skeleton_of_robot_has_the_package_the_entry_point_the_workflow_and_a_copy_of_the_pack(tmp_path):
    repository = make_pack_package.skeleton_of(
        str(ROOT / "packs" / "robot"),
        str(tmp_path),
        "1.2.0",
    )
    assert repository.endswith("ai-agent-resource-robot")
    pyproject = (tmp_path / "ai-agent-resource-robot" / "pyproject.toml").read_text(encoding="utf-8")
    assert 'name = "ai-agent-resource-robot"' in pyproject and 'version = "1.2.0"' in pyproject
    assert 'robot = "ai_agent_resource_robot"' in pyproject and '[project.entry-points."ai_agent.packs"]' in pyproject
    package = tmp_path / "ai-agent-resource-robot" / "ai_agent_resource_robot"
    assert (package / "__init__.py").is_file() and (package / "pack.json").is_file() and (package / "profiles" / "movement.json").is_file()
    workflow = (tmp_path / "ai-agent-resource-robot" / ".github" / "workflows" / "check.yml").read_text(encoding="utf-8")
    assert "check_agent.py" in workflow and "AI_AGENT_PACKS_DIR" in workflow and "secrets.AI_AGENT_READ_TOKEN" in workflow
    assert (tmp_path / "ai-agent-resource-robot" / "README.md").is_file()


def test_the_pack_default_a_bad_folder_and_an_existing_output_are_refused(tmp_path):
    with pytest.raises(ValueError, match="never a package"):
        make_pack_package.skeleton_of(
            str(ROOT / "packs" / "default"),
            str(tmp_path),
            "0.1.0",
        )
    (tmp_path / "not_a_pack").mkdir()
    with pytest.raises(ValueError, match="no profiles"):
        make_pack_package.skeleton_of(
            str(tmp_path / "not_a_pack"),
            str(tmp_path / "out"),
            "0.1.0",
        )
    make_pack_package.skeleton_of(
        str(ROOT / "packs" / "robot"),
        str(tmp_path),
        "0.1.0",
    )
    with pytest.raises(ValueError, match="already exists"):
        make_pack_package.skeleton_of(
            str(ROOT / "packs" / "robot"),
            str(tmp_path),
            "0.1.0",
        )


def test_a_skeleton_made_from_a_pack_is_found_and_assembled_as_an_installed_package(tmp_path, monkeypatch):
    site = tmp_path / "site"
    site.mkdir()
    repository = make_pack_package.skeleton_of(
        str(ROOT / "packs" / "robot"),
        str(site),
        "0.1.0",
    )
    dist_info = site / "ai_agent_resource_robot-0.1.0.dist-info"
    dist_info.mkdir()
    (dist_info / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: ai-agent-resource-robot\nVersion: 0.1.0\n",
        encoding="utf-8",
    )
    (dist_info / "entry_points.txt").write_text(
        "[ai_agent.packs]\nrobot = ai_agent_resource_robot\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(repository)
    monkeypatch.syspath_prepend(str(site))
    packs_folder = tmp_path / "packs"
    shutil.copytree(
        ROOT / "packs" / "default",
        packs_folder / "default",
    )
    settings = FakeSettings({
        "GOOGLE_API_KEY": "set",
        "ANTHROPIC_API_KEY": "set",
    })
    packs = PackConfigSource(
        str(packs_folder),
        settings,
        InstalledPackFinder(),
    )
    assert packs.is_read_only("robot") is True
    packed = PackAssembler(
        packs,
        known_names(),
        settings,
    ).assemble()
    assert packed.problems == {}
    assert "robot-movement" in packed.public_profiles() and "robot-gesture" in packed.public_profiles()
