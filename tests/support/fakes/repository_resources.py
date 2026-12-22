import json
import pathlib
from typing import Any

from engine.application.ports.outbound.resource_port import ResourcePort
from tests.support.flat_resources import RESOURCES_VIEW

REPOSITORY = pathlib.Path(__file__).resolve().parents[3]
RESOURCES = RESOURCES_VIEW       # the folder the file adapters read: the paths of the ports are relative to it


class RepositoryResources(ResourcePort):
    """The real files of the repository (prompts, schemas, config) through the resource port, for the tests that prove the application works with them. It only
    reads; a test that needs a file of its own uses `FakeResources`."""

    _root: pathlib.Path

    def __init__(self, root: pathlib.Path = RESOURCES) -> None:
        self._root = root

    def read_text(self, relative_path: str) -> str:
        return (self._root / relative_path).read_text(encoding="utf-8")

    def read_json(self, relative_path: str) -> Any:
        return json.loads(self.read_text(relative_path))
