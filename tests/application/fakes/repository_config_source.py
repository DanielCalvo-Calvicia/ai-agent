import hashlib
import json
import pathlib
from typing import Dict

from engine.application.dtos.outbound.config import ConfigError, Loaded
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from tests.application.fakes.repository_resources import RESOURCES


class RepositoryConfigSource(ConfigSourcePort):
    """The real configuration of the repository through the configuration port: every file of `profiles/`, `flows/`, `step_defs/`, `model_sets/` and `mcps/`, the catalog of
    the fields of the state and the prompts. A file or a folder whose name starts with `_` is not loaded; a file that is not JSON is named in `errors`. It only reads."""

    _root: pathlib.Path

    def __init__(self, root: pathlib.Path = RESOURCES) -> None:
        self._root = root

    def _load(self, folder: str) -> Loaded:
        loaded = Loaded()
        for path in sorted((self._root / folder).glob("*.json")):
            if path.name.startswith("_"):
                continue
            try:
                parsed_file = json.loads(path.read_text(encoding="utf-8"))
            except ValueError as error:
                loaded.errors[path.stem] = f"{folder}/{path.name}: not JSON ({error})"
                continue
            loaded.items[path.stem] = parsed_file
        return loaded

    def load_profiles(self) -> Loaded:
        return self._load("profiles")

    def load_flows(self) -> Loaded:
        return self._load("flows")

    def load_step_defs(self) -> Loaded:
        return self._load("step_defs")

    def load_model_sets(self) -> Loaded:
        return self._load("model_sets")

    def load_mcp_servers(self) -> Loaded:
        loaded = Loaded()
        for file in self._load("mcps").items.values():
            loaded.items.update(file)
        return loaded

    def load_state_fields(self) -> Loaded:
        catalog_path = self._root / "config" / "state_fields.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        return Loaded(items=dict(catalog["fields"]))

    def read_definition(self, kind: str, name: str):
        raise NotImplementedError("the repository is only read")

    def list_definitions(self, kind: str):
        raise NotImplementedError("the repository is only read")

    def write_definition(self, kind: str, name: str, content) -> None:
        raise NotImplementedError("the repository is only read")

    def remove_definition(self, kind: str, name: str) -> bool:
        raise NotImplementedError("the repository is only read")

    def fingerprint(self) -> str:
        digest = hashlib.sha256()
        for path in sorted(self._root.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                status = path.stat()
                digest.update(f"{path.relative_to(self._root).as_posix()}|{status.st_size}|{status.st_mtime_ns}".encode("utf-8"))
        return digest.hexdigest()

    def load_prompt(self, name: str) -> str:
        try:
            return (self._root / name).read_text(encoding="utf-8")
        except OSError as error:
            raise ConfigError(f"{name}: the prompt cannot be read ({error.strerror or type(error).__name__})") from None
