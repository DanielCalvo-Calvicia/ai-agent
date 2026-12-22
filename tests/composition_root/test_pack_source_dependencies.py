"""T-15.3: where the packs are read from: `packs/` of the project, or the folder `AI_AGENT_PACKS_DIR` names."""
import json
import os

from composition_root.config.project_paths import ProjectPaths
from composition_root.dependencies.engine.pack_source_dependencies import new_pack_source
from tests.support.fakes import FakeSettings


def _profile(folder, pack, name):
    path = folder / pack / "profiles" / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"schema_version": 1, "name": name}),
        encoding="utf-8",
    )


def test_the_packs_are_in_the_packs_folder_of_the_project_by_default(tmp_path):
    paths = ProjectPaths(str(tmp_path))
    assert paths.packs_root == os.path.join(
        str(tmp_path),
        "packs",
    )
    _profile(tmp_path / "packs", "default", "chat")
    source = new_pack_source(
        paths.root,
        paths.packs_root,
        FakeSettings(),
    )
    assert list(source.list_packs().packs) == ["default"]


def test_a_relative_packs_dir_is_relative_to_the_project(tmp_path):
    paths = ProjectPaths(str(tmp_path))
    _profile(tmp_path / "elsewhere", "default", "chat")
    _profile(tmp_path / "elsewhere", "robot", "movement")
    source = new_pack_source(
        paths.root,
        paths.packs_root,
        FakeSettings({"AI_AGENT_PACKS_DIR": "elsewhere"}),
    )
    assert sorted(source.list_packs().packs) == ["default", "robot"]


def test_an_absolute_packs_dir_is_used_as_it_is(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    outside = tmp_path / "outside"
    _profile(outside, "default", "chat")
    paths = ProjectPaths(str(project))
    source = new_pack_source(
        paths.root,
        paths.packs_root,
        FakeSettings({"AI_AGENT_PACKS_DIR": str(outside)}),
    )
    assert list(source.list_packs().packs) == ["default"]
