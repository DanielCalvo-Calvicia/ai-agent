"""T-15.10 (ADR-025): a pack installed as a pip package is found through the entry-point group `ai_agent.packs`, is read-only, loads like the same pack as a folder of `packs/`, and a
name held twice or a package called `default` is refused with the names in the message. The package is a real `dist-info` on `sys.path`, so `importlib.metadata` finds it as it
finds any installed one."""
import shutil

import pytest

from engine.application.assembly.pack_assembler import PackAssembler
from engine.infrastructure.outbound.config.installed_pack_finder import InstalledPackFinder
from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource
from composition_root.containers.session_runtime.known_names_container import known_names
from tests.support.assembly import ROOT
from tests.support.fakes import FakeSettings

PACKS = ROOT / "packs"
SETTINGS = {
    "GOOGLE_API_KEY": "set",
    "ANTHROPIC_API_KEY": "set",
    "DYNAMICS_MCP_URL": "http://placeholder.invalid/mcp",
}


def install(site, pack_name, package_name, source_pack="robot", distribution=None):
    """Puts the files of a real pack in `<site>/<package_name>/` and an entry point `ai_agent.packs: <pack_name> = <package_name>` in a `dist-info`."""
    shutil.copytree(
        PACKS / source_pack,
        site / package_name,
    )
    (site / package_name / "__init__.py").write_text(
        "",
        encoding="utf-8",
    )
    dist_info = site / f"{distribution or package_name}-1.0.0.dist-info"
    dist_info.mkdir()
    (dist_info / "METADATA").write_text(
        f"Metadata-Version: 2.1\nName: {distribution or package_name}\nVersion: 1.0.0\n",
        encoding="utf-8",
    )
    (dist_info / "entry_points.txt").write_text(
        f"[ai_agent.packs]\n{pack_name} = {package_name}\n",
        encoding="utf-8",
    )


@pytest.fixture
def site(tmp_path, monkeypatch):
    site_folder = tmp_path / "site-packages"
    site_folder.mkdir()
    monkeypatch.syspath_prepend(str(site_folder))
    return site_folder


def own_packs(tmp_path, *names):
    root = tmp_path / "packs"
    for name in names:
        shutil.copytree(
            PACKS / name,
            root / name,
        )
    return root


def source(root, finder=True, **settings):
    values = dict(SETTINGS)
    values.update(settings)
    installed = None
    if finder:
        installed = InstalledPackFinder()
    return PackConfigSource(
        str(root),
        FakeSettings(values),
        installed,
    )


def test_an_installed_package_is_a_pack_next_to_the_folders_and_is_read_only(tmp_path, site):
    install(
        site,
        "robot",
        "ai_agent_resource_robot",
    )
    packs = source(own_packs(
        tmp_path,
        "default",
        "dynamics",
    ))
    listing = packs.list_packs()
    assert listing.errors == {} and sorted(listing.packs) == ["default", "dynamics", "robot"]
    assert packs.is_read_only("robot") is True
    assert packs.is_read_only("dynamics") is False and packs.is_read_only("default") is False


def test_a_pack_loads_the_same_from_a_package_as_from_a_folder_of_packs(tmp_path, site):
    install(
        site,
        "robot",
        "ai_agent_resource_robot",
    )
    from_folder = PackAssembler(
        source(
            own_packs(
                tmp_path,
                "default",
                "robot",
            ),
            finder=False,
        ),
        known_names(),
        FakeSettings(SETTINGS),
    ).assemble()
    from_package = PackAssembler(
        source(own_packs(
            tmp_path / "other",
            "default",
        )),
        known_names(),
        FakeSettings(SETTINGS),
    ).assemble()
    assert from_folder.problems == {} and from_package.problems == {}
    assert from_package.public_profiles() == from_folder.public_profiles()
    for local_name in from_folder.assemblies["robot"].configuration.profiles:
        assert from_package.assemblies["robot"].hashes.hash_of(local_name) == from_folder.assemblies["robot"].hashes.hash_of(local_name)


def test_a_package_called_default_is_refused_and_the_folder_default_stays(tmp_path, site):
    install(
        site,
        "default",
        "ai_agent_resource_default",
        source_pack="default",
    )
    packs = source(own_packs(
        tmp_path,
        "default",
    ))
    listing = packs.list_packs()
    assert "default" in listing.packs and packs.is_read_only("default") is False
    assert "packages/default" in listing.errors and "never a package" in listing.errors["packages/default"]


def test_the_same_pack_name_as_a_folder_and_as_a_package_is_refused_naming_both(tmp_path, site):
    install(
        site,
        "robot",
        "ai_agent_resource_robot",
    )
    packs = source(own_packs(
        tmp_path,
        "default",
        "robot",
    ))
    listing = packs.list_packs()
    message = listing.errors["packages/robot"]
    assert "robot" in message and "folder of the project" in message and "installed package" in message and "ai_agent_resource_robot" in message
    assert "robot" not in listing.packs


def test_two_packages_claiming_one_pack_name_are_refused(tmp_path, site):
    install(
        site,
        "robot",
        "ai_agent_resource_robot",
    )
    install(
        site,
        "robot",
        "ai_agent_resource_robot_two",
        distribution="ai_agent_resource_robot_two",
    )
    packs = source(own_packs(
        tmp_path,
        "default",
    ))
    listing = packs.list_packs()
    assert "installed twice" in listing.errors["packages/robot"] and "ai_agent_resource_robot" in listing.errors["packages/robot"]
    assert "robot" not in listing.packs


def test_a_package_that_cannot_be_imported_is_named_and_the_others_still_load(tmp_path, site):
    install(
        site,
        "robot",
        "ai_agent_resource_robot",
    )
    dist_info = site / "ai_agent_resource_ghost-1.0.0.dist-info"
    dist_info.mkdir()
    (dist_info / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: ai_agent_resource_ghost\nVersion: 1.0.0\n",
        encoding="utf-8",
    )
    (dist_info / "entry_points.txt").write_text(
        "[ai_agent.packs]\nghost = ai_agent_resource_not_there\n",
        encoding="utf-8",
    )
    packs = source(own_packs(
        tmp_path,
        "default",
    ))
    listing = packs.list_packs()
    assert "robot" in listing.packs and "ai_agent_resource_not_there" in listing.errors["packages/ghost"]


def test_the_fingerprint_changes_with_an_installed_pack_and_the_profiles_carry_its_public_name(tmp_path, site):
    packs_folder = own_packs(
        tmp_path,
        "default",
    )
    before = source(packs_folder).fingerprint()
    install(
        site,
        "robot",
        "ai_agent_resource_robot",
    )
    packs = source(packs_folder)
    assert packs.fingerprint() != before
    assert "robot-movement" in packs.load_profiles().items and "robot-gesture" in packs.load_profiles().items


def test_with_no_finder_no_package_is_read(tmp_path, site):
    install(
        site,
        "robot",
        "ai_agent_resource_robot",
    )
    packs = source(
        own_packs(
            tmp_path,
            "default",
        ),
        finder=False,
    )
    assert sorted(packs.list_packs().packs) == ["default"] and packs.is_read_only("robot") is False
