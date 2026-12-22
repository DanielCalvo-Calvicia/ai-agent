from abc import ABC, abstractmethod

from engine.application.dtos.outbound.config import Loaded
from engine.application.dtos.outbound.packs import PackListing
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.application.ports.outbound.resource_port import ResourcePort

# Used by: `PlatformContainer`, `new_definitions_service()`, `new_pack_source()`, `new_platform_adapter()`, `new_config_watcher()`, `PackAssembler`,
# `PackedDefinitionsService`, `ConfigLoader`, `PlatformService`, `ConfigWatchHandler` and 1 more.
# Path: composition_root/containers/engine/platform_container.py, composition_root/dependencies/engine/catalog_dependencies.py,
# composition_root/dependencies/engine/pack_source_dependencies.py, composition_root/dependencies/engine/session_runtime_link_dependencies.py,
# composition_root/dependencies/engine/watcher_dependencies.py, engine/application/assembly/pack_assembler.py,
# engine/application/catalog/packed_definitions_service.py, engine/application/services/files/config_loader.py and 3 more files
# Used for: The packs the agent is made of (ADR-025): each one is a self-contained folder with the layout of `resources/`, read through its own
# `ConfigSourcePort`.
class PackSourcePort(ABC):
    """The packs the agent is made of (ADR-025): each one is a self-contained folder with the layout of `resources/`, read through its own `ConfigSourcePort`.

    A profile's name crosses packs as `<pack>-<profile>`; every other name is local to its pack. A pack that cannot be used (a bad folder name, an unreadable
    `pack.json`, no profile) is named in the listing's `errors`; it never stops the listing."""

    @abstractmethod
    def list_packs(self) -> PackListing:
        """The packs found and the problems found with them, including the one of a missing `default` (the service does not start without it)."""
        raise NotImplementedError

    @abstractmethod
    def source_of(self, pack_name: str) -> ConfigSourcePort:
        """The source that reads one pack as if its folder were the whole `resources/`. Raises `ConfigError` for a name that is not a pack."""
        raise NotImplementedError

    @abstractmethod
    def load_profiles(self) -> Loaded:
        """The profiles of every good pack merged under their public names (`<pack>-<profile>`), with their files' content as it is; a profile file that cannot be read is
        in `errors` under the same public name."""
        raise NotImplementedError

    @abstractmethod
    def fingerprint(self) -> str:
        """A short text that changes when a pack is added, removed or changed (a file of it, or its `pack.json`) and stays the same when nothing does."""
        raise NotImplementedError

    @abstractmethod
    def exists(self) -> bool:
        """Whether there is a packs folder at all. While `resources/` still holds the agent (the epic T-15 is moving it), no folder means the old layout and no pack rule applies."""
        raise NotImplementedError

    @abstractmethod
    def is_read_only(self, pack_name: str) -> bool:
        """Whether a pack cannot be written (an installed package, T-15.10). A pack that is a folder of this project can."""
        raise NotImplementedError

    @abstractmethod
    def resources_of(self, pack_name: str) -> ResourcePort:
        """The files of one pack (its schemas, for example) by a path from the pack's folder, as `ResourcePort` gives them for the whole `resources/`."""
        raise NotImplementedError
