import json
import os
from typing import Any

from engine.application.ports.outbound.resource_port import ResourcePort


# Used by: `new_resources()`; the tests also use it.
# Path: composition_root/dependencies/engine/resources_dependencies.py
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
        if relative_path.startswith((
            "/",
            "\\",
        )) or os.path.isabs(relative_path) or os.path.commonpath([
            self.root,
            path,
        ]) != self.root:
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
