import hashlib
import json
import os
from typing import Dict, List, Optional, Tuple

from engine.application.dtos.outbound.config import ConfigError, Loaded

from engine.application.dtos.outbound.packs import DEFAULT_PACK, InvalidValue, LocalProfileName, Pack, PackListing, PackName, ProfileName
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.application.ports.outbound.pack_source_port import PackSourcePort
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.infrastructure.outbound.config.file_config_source import FileConfigSource
from engine.infrastructure.outbound.config.file_resources import FileResources
from engine.infrastructure.outbound.config.installed_pack_finder import InstalledPackFinder

PACK_FILE = "pack.json"
_IGNORED_PREFIXES = ("_", ".")


# Used by: `new_pack_source()`; the tests also use it.
# Path: composition_root/dependencies/engine/pack_source_dependencies.py
# Used for: Finds the packs in a folder (`packs/`, or the one `AI_AGENT_PACKS_DIR` names): every subfolder is a pack whose name is the folder's, with the layout
# of `resources/` and an optional `pack.json`.
class PackConfigSource(PackSourcePort):
    """Finds the packs in a folder (`packs/`, or the one `AI_AGENT_PACKS_DIR` names): every subfolder is a pack whose name is the folder's, with the layout of
    `resources/` and an optional `pack.json`. A subfolder whose name starts with `_` or `.` and a plain file are ignored.

    Each pack is read through its own `FileConfigSource` rooted in its folder, so everything a pack names (a prompt path, a flow of a profile) is looked for inside it and a path
    that leaves the folder is refused. The pack `default` must exist; the others are optional. It never stops on a bad pack: the listing names the problem.

    Next to the folders it lists the packs installed as pip packages (`installed`, T-15.10): they are read-only, and a pack name held twice (two folders and packages, or a
    folder and a package) or a package called `default` is an error of the listing naming both."""

    root: str
    _settings: SettingsPort
    _installed: Optional[InstalledPackFinder]
    _located: Optional[Dict[str, str]]
    _located_for: Tuple[str, ...]
    _clashes: Dict[str, str]

    def __init__(self, root: str, settings: SettingsPort, installed: Optional[InstalledPackFinder] = None) -> None:
        self.root = os.path.abspath(root)
        self._settings = settings
        self._installed = installed
        self._located = None
        self._located_for = ()
        self._clashes = {}

    def list_packs(self) -> PackListing:
        listing = PackListing()
        for folder_name in self._folder_names():
            self._add_pack(
                listing,
                folder_name,
            )
        for key, message in self._package_errors().items():
            listing.errors[key] = message
        if DEFAULT_PACK not in listing.packs and f"packs/{DEFAULT_PACK}" not in listing.errors:
            listing.errors["packs"] = f"the pack {DEFAULT_PACK!r} is missing: it must be the folder packs/{DEFAULT_PACK}"
        return listing

    def source_of(self, pack_name: str) -> ConfigSourcePort:
        pack_folder = self._locations().get(pack_name, "")
        valid_name = self._valid_pack_name(pack_name)
        if valid_name is None or not os.path.isdir(pack_folder) or pack_name.startswith(_IGNORED_PREFIXES):
            raise ConfigError(f"{pack_name!r} is not a pack")
        return FileConfigSource(
            pack_folder,
            self._settings,
        )

    def exists(self) -> bool:
        return os.path.isdir(self.root)

    def is_read_only(self, pack_name: str) -> bool:
        installed_folder = self._installed_folders().get(pack_name)
        return installed_folder is not None and self._locations().get(pack_name) == installed_folder      # a folder of the project can be written; a package cannot

    def resources_of(self, pack_name: str) -> ResourcePort:
        self.source_of(pack_name)
        return FileResources(self._locations()[pack_name])

    def load_profiles(self) -> Loaded:
        merged = Loaded()
        listing = self.list_packs()
        for pack_name in sorted(listing.packs):
            pack_profiles = self.source_of(pack_name).load_profiles()
            for local_name, content in pack_profiles.items.items():
                public_name = self._public_name(pack_name, local_name)
                merged.items[public_name] = content
            for local_name, message in pack_profiles.errors.items():
                public_name = self._public_name(pack_name, local_name)
                merged.errors[public_name] = message
        return merged

    def fingerprint(self) -> str:
        digest = hashlib.sha256()
        for folder_name in self._folder_names():
            digest.update(f"{folder_name};".encode("utf-8"))
            digest.update(self._pack_file_entry(folder_name).encode("utf-8"))
            pack_folder = self._locations()[folder_name]
            pack_fingerprint = FileConfigSource(
                pack_folder,
                self._settings,
            ).fingerprint()
            digest.update(pack_fingerprint.encode("utf-8"))
        return digest.hexdigest()

    # -----------------------------------------------

    def _own_folder_names(self) -> List[str]:
        if not os.path.isdir(self.root):
            return []
        names = []
        for entry_name in sorted(os.listdir(self.root)):
            if entry_name.startswith(_IGNORED_PREFIXES):
                continue
            if os.path.isdir(os.path.join(self.root, entry_name)):
                names.append(entry_name)
        return names

    def _installed_folders(self) -> Dict[str, str]:
        if self._installed is None:
            return {}
        folders, _ = self._installed.find()
        return folders

    def _package_errors(self) -> Dict[str, str]:
        """The packages that cannot be used and the names two places claim, found once (an install changes only with a restart)."""
        self._locations()
        errors: Dict[str, str] = dict(self._clashes)
        if self._installed is not None:
            _, installed_errors = self._installed.find()
            errors.update(installed_errors)
        return errors

    def _locations(self) -> Dict[str, str]:
        """The folder of every pack that can be used, by pack name: the folders of `packs/` and the installed packages. A name held twice and a package called `default`
        are left out and named in `_clashes`."""
        own_names = self._own_folder_names()
        if self._located is not None and self._located_for == tuple(own_names):
            return self._located
        locations: Dict[str, str] = {}
        clashes: Dict[str, str] = {}
        for folder_name in own_names:
            locations[folder_name] = os.path.join(self.root, folder_name)
        for pack_name, package_folder in sorted(self._installed_folders().items()):
            key = f"packages/{pack_name}"
            if pack_name == DEFAULT_PACK:
                clashes[key] = f"the pack {DEFAULT_PACK!r} is part of this project (packs/{DEFAULT_PACK}) and is never a package: remove the installed package that claims it"
            elif pack_name in locations:
                clashes[key] = (
                    f"the pack {pack_name!r} is both a folder of the project ({locations[pack_name]}) and an installed package ({package_folder}): "
                    f"a pack name is held once"
                )
                del locations[pack_name]
            else:
                locations[pack_name] = package_folder
        self._located = locations
        self._located_for = tuple(own_names)
        self._clashes = clashes
        return locations

    def _folder_names(self) -> List[str]:
        return sorted(self._locations())

    @staticmethod
    def _valid_pack_name(folder_name: str):
        try:
            return PackName(folder_name)
        except InvalidValue:
            return None

    @staticmethod
    def _public_name(pack_name: str, local_name: str) -> str:
        try:
            return ProfileName.of_pack(
                PackName(pack_name),
                LocalProfileName(local_name),
            ).value
        except InvalidValue:
            return f"{pack_name}-{local_name}"

    def _add_pack(self, listing: PackListing, folder_name: str) -> None:
        key = f"packs/{folder_name}"
        pack_name = self._valid_pack_name(folder_name)
        if pack_name is None:
            listing.errors[key] = (
                f"{folder_name!r} is not a valid pack name: use lower-case letters, digits and `_`, starting with a letter or a digit "
                f"(a `-` is the separator of <pack>-<profile>)"
            )
            return
        pack_folder = self._locations()[folder_name]
        if not os.listdir(pack_folder):
            listing.errors[key] = f"the pack folder {folder_name!r} is empty"
            return
        try:
            profile_names = self._profile_names(pack_folder)
        except InvalidValue as error:
            listing.errors[key] = f"{key}: a profile file has a name the pack cannot use ({error})"
            return
        try:
            pack_json = self._read_pack_json(pack_folder)
            pack = Pack.from_dict(
                pack_name,
                pack_json,
                profiles=profile_names,
            )
        except (ConfigError, InvalidValue) as error:
            listing.errors[key] = f"{key}: {PACK_FILE}: {error}"
            return
        if not pack.profiles:
            listing.errors[key] = f"the pack {folder_name!r} has no profile: a pack that gives nothing is a mistake"
            return
        listing.packs[folder_name] = pack

    def _profile_names(self, pack_folder: str):
        pack_profiles = FileConfigSource(
            pack_folder,
            self._settings,
        ).load_profiles()
        names = []
        for local_name in sorted(set(pack_profiles.items) | set(pack_profiles.errors)):
            names.append(LocalProfileName(local_name))
        return tuple(names)

    @staticmethod
    def _read_pack_json(pack_folder: str) -> Dict:
        path = os.path.join(pack_folder, PACK_FILE)
        if not os.path.isfile(path):
            return {}
        try:
            with open(path, "r", encoding="utf-8") as file:
                content = json.load(file)
        except json.JSONDecodeError as error:
            raise ConfigError(f"is not valid JSON: line {error.lineno}, column {error.colno}: {error.msg}") from None
        except OSError as error:
            raise ConfigError(f"cannot be read ({error.strerror or type(error).__name__})") from None
        return content

    def _pack_file_entry(self, folder_name: str) -> str:
        path = os.path.join(
            self._locations()[folder_name],
            PACK_FILE,
        )
        try:
            status = os.stat(path)
        except OSError:
            return "no-pack-json;"
        return f"{status.st_size}|{status.st_mtime_ns};"
