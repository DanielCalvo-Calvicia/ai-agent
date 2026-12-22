import importlib.metadata
import importlib.resources
import os
from typing import Dict, Tuple

ENTRY_POINT_GROUP = "ai_agent.packs"


# Used by: `new_pack_source()`, `PackConfigSource`; the tests also use it.
# Path: composition_root/dependencies/engine/pack_source_dependencies.py, engine/infrastructure/outbound/config/pack_config_source.py
# Used for: Finds the packs installed as pip packages (ADR-025, T-15.10): every entry point of the group `ai_agent.packs` is one pack.
class InstalledPackFinder:
    """Finds the packs installed as pip packages (ADR-025, T-15.10): every entry point of the group `ai_agent.packs` is one pack. Its NAME is the pack's name and its VALUE is
    the importable package that holds the pack's files (`dynamics = ai_agent_resource_dynamics`); the folder of that package is the pack's folder, with the layout of `resources/`.

    It reads what is installed once and keeps it: a pack that is installed later needs a restart. It names a package it cannot use (its folder cannot be found, or two
    packages claim one name) and never stops."""

    group: str
    _folders: Dict[str, str]
    _errors: Dict[str, str]
    _searched: bool

    def __init__(self, group: str = ENTRY_POINT_GROUP) -> None:
        self.group = group
        self._folders = {}
        self._errors = {}
        self._searched = False

    def find(self) -> Tuple[Dict[str, str], Dict[str, str]]:
        """`(folders, errors)`: the folder of each installed pack by pack name, and a message for each package that cannot be used, by `packages/<name>`."""
        if not self._searched:
            self._search()
            self._searched = True
        return dict(self._folders), dict(self._errors)

    def _search(self) -> None:
        for entry_point in sorted(
            importlib.metadata.entry_points(group=self.group),
            key=self._sort_key,
        ):
            self._add(
                entry_point.name,
                entry_point.value.split(":")[0].strip(),
            )

    @staticmethod
    def _sort_key(entry_point) -> Tuple[str, str]:
        return entry_point.name, entry_point.value

    def _add(self, pack_name: str, package_name: str) -> None:
        key = f"packages/{pack_name}"
        if pack_name in self._folders or key in self._errors:
            self._errors[key] = f"the pack {pack_name!r} is installed twice (also by the package {package_name!r}): a pack name is held by one package"
            self._folders.pop(pack_name, None)
            return
        try:
            folder = str(importlib.resources.files(package_name))
        except (ModuleNotFoundError, TypeError, ValueError) as error:
            self._errors[key] = f"the package {package_name!r} cannot be found ({type(error).__name__})"
            return
        if not os.path.isdir(folder):
            self._errors[key] = f"the package {package_name!r} is not a folder on disk (a zipped install cannot be read)"
            return
        self._folders[pack_name] = folder
