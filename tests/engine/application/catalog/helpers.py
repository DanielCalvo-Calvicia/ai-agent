"""What the tests of the catalog build: a copy of the real `resources/` in a temporary folder (so a test can change a file), read by the real file adapters."""
import json
import pathlib
import shutil

from engine.application.assembly.agent_assembler import AgentAssembler
from engine.application.catalog.configuration_catalog import ConfigurationCatalog
from engine.application.catalog.configuration_service import ConfigurationService
from composition_root.dependencies.engine.assembly_dependencies import new_assembler
from composition_root.dependencies.engine.catalog_dependencies import new_catalog, new_configuration_service
from composition_root.dependencies.session_runtime.known_names_dependencies import new_known_names
from engine.infrastructure.outbound.config.file_config_source import FileConfigSource
from engine.infrastructure.outbound.config.file_resources import FileResources
from tests.support.fakes import FakeSettings
from tests.support.flat_resources import RESOURCES_VIEW

REAL_RESOURCES = RESOURCES_VIEW


class Copy:
    """The pieces over one copy of the resources: the folder, the source, the assembler, the catalog and the service."""

    folder: pathlib.Path
    source: FileConfigSource
    assembler: AgentAssembler
    catalog: ConfigurationCatalog
    service: ConfigurationService

    def __init__(self, folder: pathlib.Path) -> None:
        self.folder = folder
        self.source = FileConfigSource(
            str(folder),
            FakeSettings(),
        )
        self.assembler = new_assembler(
            self.source,
            FileResources(str(folder)),
            new_known_names(),
        )
        self.catalog = new_catalog(
            self.assembler.assemble(),
            self.source.fingerprint(),
        )
        self.service = new_configuration_service(
            self.assembler,
            self.source,
            self.catalog,
        )

    def edit_profile(self, name: str, **changes) -> None:
        path = self.folder / "profiles" / f"{name}.json"
        profile = json.loads(path.read_text(encoding="utf-8"))
        profile.update(changes)
        path.write_text(
            json.dumps(
                profile,
                indent=2,
            ),
            encoding="utf-8",
        )

    def write_profile_text(self, name: str, text: str) -> None:
        (self.folder / "profiles" / f"{name}.json").write_text(
            text,
            encoding="utf-8",
        )


def copy_of_resources(tmp_path: pathlib.Path) -> Copy:
    folder = tmp_path / "resources"
    shutil.copytree(
        REAL_RESOURCES,
        folder,
    )
    return Copy(folder)
