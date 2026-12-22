"""T-15.4: the service does not start when there is a packs folder and a pack is broken or `default` cannot run; with no packs folder nothing changes."""
import pathlib
import shutil

import pytest

from composition_root.startup.pack_startup_report import PackStartupReport
from composition_root.startup.startup_errors import StartupError
from composition_root.dependencies.session_runtime.known_names_dependencies import new_known_names
from engine.application.assembly.pack_assembler import PackAssembler
from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource
from tests.support.fakes import FakeSettings
from tests.support.flat_resources import RESOURCES_VIEW

REAL_RESOURCES = RESOURCES_VIEW


def _assembler(packs_folder):
    return PackAssembler(
        PackConfigSource(
            str(packs_folder),
            FakeSettings(),
        ),
        new_known_names(),
        FakeSettings(),
    )


def _pack(packs_folder, name):
    shutil.copytree(
        REAL_RESOURCES,
        packs_folder / name,
    )
    return packs_folder / name


def test_without_a_pack_assembler_or_a_packs_folder_nothing_is_checked(tmp_path):
    PackStartupReport(None).check()
    PackStartupReport(_assembler(tmp_path / "nothing")).check()


def test_good_packs_start(tmp_path):
    _pack(tmp_path, "default")
    _pack(tmp_path, "extra")
    PackStartupReport(_assembler(tmp_path)).check()


def test_a_broken_pack_stops_the_service_naming_the_pack_and_the_file(tmp_path):
    _pack(tmp_path, "default")
    extra = _pack(tmp_path, "extra")
    (extra / "profiles" / "chat.json").write_text("{ broken", encoding="utf-8")
    with pytest.raises(StartupError) as stopped:
        PackStartupReport(_assembler(tmp_path)).check()
    assert "packs/extra/profiles/chat" in str(stopped.value)


def test_a_missing_default_pack_stops_the_service(tmp_path):
    _pack(tmp_path, "extra")
    with pytest.raises(StartupError) as stopped:
        PackStartupReport(_assembler(tmp_path)).check()
    assert "default" in str(stopped.value)


def test_a_variable_a_pack_needs_stops_the_service_naming_the_pack(tmp_path):
    _pack(tmp_path, "default")
    extra = _pack(tmp_path, "extra")
    (extra / "pack.json").write_text(
        '{"requires_env": ["EXTRA_NEEDS_THIS"]}',
        encoding="utf-8",
    )
    with pytest.raises(StartupError) as stopped:
        PackStartupReport(_assembler(tmp_path)).check()
    assert "packs/extra/env/EXTRA_NEEDS_THIS" in str(stopped.value)
