import json
import os
from typing import Any

from engine.application.ports.outbound.resource_port import ResourcePort


# Used by: `new_resources()`, `PackConfigSource`; the tests also use it.
# Path: composition_root/dependencies/engine/resources_dependencies.py, engine/infrastructure/outbound/config/pack_config_source.py
# Used for: The files of the project folder, by a path from its root written with `/`.
class FileResources(ResourcePort):
    """The files of the project folder, by a path from its root written with `/`. A path that leaves the folder (`..`, an absolute path) is refused: a name that comes from a
    configuration file must never read anything else. Raises `OSError` when a file cannot be read (a refused path is a `PermissionError`) and `ValueError` when it is not JSON."""

    root: str

    def __init__(self, root: str) -> None:
        self.root = os.path.abspath(root)

    def _path(self, relative_path: str) -> str:
        path = os.path.abspath(os.path.join(
            self.root,
            *relative_path.split("/"),
        ))
        starts_at_a_root = relative_path.startswith((
            "/",
            "\\",
        ))
        starts_with_a_drive = len(relative_path) >= 2 and relative_path[0].isalpha() and relative_path[1] == ":"
        leaves_the_project = os.path.commonpath([
            self.root,
            path,
        ]) != self.root
        if starts_at_a_root or starts_with_a_drive or os.path.isabs(relative_path) or leaves_the_project:
            raise PermissionError(f"{relative_path}: a path must be inside the project")
        return path

    def read_text(self, relative_path: str) -> str:
        with open(
            self._path(relative_path),
            "r",
            encoding="utf-8",
        ) as file:
            return file.read()

    def read_json(self, relative_path: str) -> Any:
        with open(
            self._path(relative_path),
            "r",
            encoding="utf-8",
        ) as file:
            return json.load(file)
