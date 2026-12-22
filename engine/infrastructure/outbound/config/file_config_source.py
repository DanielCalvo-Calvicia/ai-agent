import hashlib
import json
import os
import re
from typing import Any

from engine.application.dtos.outbound.config import ConfigError, Loaded
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.infrastructure.outbound.config.definition_files import DefinitionFiles

WATCHED_FOLDERS = ("profiles", "flows", "step_defs", "model_sets", "mcps", "prompts")
_ENV_REFERENCE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


# Used by: `new_config_source()`, `PackConfigSource`; the tests also use it.
# Path: composition_root/dependencies/engine/config_source_dependencies.py, engine/infrastructure/outbound/config/pack_config_source.py
# Used for: Reads the configuration from the folders of the project: `profiles/`, `flows/`, `step_defs/`, `model_sets/` (one JSON file each, a file or a folder
# whose name starts with `_` is not loaded), `mcps/` (one file per group of ...
class FileConfigSource(ConfigSourcePort):
    """Reads the configuration from the folders of the project: `profiles/`, `flows/`, `step_defs/`, `model_sets/` (one JSON file each, a file or a folder whose name starts with `_`
    is not loaded), `mcps/` (one file per group of servers; every file is loaded, `_` too), `config/state_fields.json` and the prompt files. A file that cannot be read is named in
    `Loaded.errors` and the others are still loaded; it never stops the load. It was `FileConfigSource` and the loader of `mcps/`.

    The MCP servers: `${NAME}` in every string of a file becomes the setting of that name (one that is not set stays as written). **Every server is returned**, whatever its type
    or its address: the assembly needs the names and the allowed tools of all of them to check a profile, and a server that is down or unset must not disable the profiles that
    name it. Which ones the service can reach is the MCP adapter's business."""

    root: str
    _settings: SettingsPort
    _definitions: DefinitionFiles

    def __init__(self, root: str, settings: SettingsPort) -> None:
        self.root = os.path.abspath(root)
        self._settings = settings
        self._definitions = DefinitionFiles(self.root)

    def load_profiles(self) -> Loaded:
        return self._load("profiles", check_name=True)

    def load_flows(self) -> Loaded:
        return self._load("flows", check_name=True)

    def load_step_defs(self) -> Loaded:
        return self._load("step_defs", check_name=True)

    def load_model_sets(self) -> Loaded:
        return self._load("model_sets", check_name=True)

    def load_mcp_servers(self) -> Loaded:
        loaded = Loaded()
        files = self._load("mcps", check_name=False, skip_underscore=False)
        loaded.errors.update(files.errors)
        for file_content in files.items.values():
            for server_name, config in file_content.items():
                if isinstance(config, dict):
                    loaded.items[server_name] = self._expand(config)
                else:
                    loaded.errors[server_name] = f"mcps: the settings of {server_name!r} must be an object"
        return loaded

    def load_state_fields(self) -> Loaded:
        loaded = Loaded()
        path = os.path.join(self.root, "config", "state_fields.json")
        if not os.path.isfile(path):
            return loaded
        try:
            state_fields_file = self._read(path, "state_fields", check_name=False)
            fields = state_fields_file.get("fields")
            if not isinstance(fields, dict):
                raise ConfigError("config/state_fields.json must hold an object `fields`")
            loaded.items.update(fields)
        except ConfigError as error:
            loaded.errors["state_fields"] = str(error)
        return loaded

    def read_definition(self, kind: str, name: str) -> Any:
        return self._definitions.read(kind, name)

    def list_definitions(self, kind: str) -> list:
        return self._definitions.names(kind)

    def write_definition(self, kind: str, name: str, content: Any) -> None:
        self._definitions.write(kind, name, content)

    def remove_definition(self, kind: str, name: str) -> bool:
        return self._definitions.remove(kind, name)

    def fingerprint(self) -> str:
        """The SHA-256 of the name, size and modification time of every file the agent is made of (the six folders of declarations, `config/state_fields.json` and `prompts/`),
        so a file that is added, removed or saved again changes it. The content is not read."""
        digest = hashlib.sha256()
        places = []
        for folder in WATCHED_FOLDERS:
            places.append(os.path.join(self.root, folder))
        places.append(os.path.join(self.root, "config", "state_fields.json"))
        for place in places:
            for path in self._files_under(place):
                try:
                    status = os.stat(path)
                except OSError:
                    continue
                relative = os.path.relpath(path, self.root).replace(os.sep, "/")
                entry = f"{relative}|{status.st_size}|{status.st_mtime_ns};"
                digest.update(entry.encode("utf-8"))
        return digest.hexdigest()

    @staticmethod
    def _files_under(place: str) -> list:
        if os.path.isfile(place):
            return [place]
        found = []
        for folder, _, names in os.walk(place):
            for name in names:
                found.append(os.path.join(folder, name))
        return sorted(found)

    def load_prompt(self, name: str) -> str:
        path = self._inside_root(name)
        try:
            with open(path, "r", encoding="utf-8") as file:
                return file.read()
        except OSError as error:
            raise ConfigError(f"{name}: the prompt cannot be read ({error.strerror or type(error).__name__})") from None

    # -----------------------------------------------

    def _inside_root(self, name: str) -> str:
        """A name comes from a configuration file: it must stay inside the project."""
        path = os.path.abspath(os.path.join(self.root, name))
        starts_at_a_root = name.startswith((
            "/",
            "\\",
        ))
        starts_with_a_drive = len(name) >= 2 and name[0].isalpha() and name[1] == ":"
        leaves_the_project = os.path.commonpath([
            self.root,
            path,
        ]) != self.root
        if starts_at_a_root or starts_with_a_drive or os.path.isabs(name) or leaves_the_project:
            raise ConfigError(f"{name}: a prompt must be a path inside the project")
        return path

    def _load(self, folder: str, check_name: bool, skip_underscore: bool = True) -> Loaded:
        loaded = Loaded()
        base = os.path.join(self.root, folder)
        if not os.path.isdir(base):
            return loaded
        for file_name in sorted(os.listdir(base)):
            path = os.path.join(base, file_name)
            if not file_name.endswith(".json") or (skip_underscore and file_name.startswith("_")) or not os.path.isfile(path):
                continue
            name = file_name[:-len(".json")]
            try:
                loaded.items[name] = self._read(path, name, check_name)
            except ConfigError as error:
                loaded.errors[name] = str(error)
        return loaded

    @staticmethod
    def _read(path: str, name: str, check_name: bool) -> dict:
        label = os.path.join(
            os.path.basename(os.path.dirname(path)),
            os.path.basename(path),
        ).replace(
            os.sep,
            "/",
        )
        try:
            with open(path, "r", encoding="utf-8") as file:
                content = json.load(file)
        except json.JSONDecodeError as error:
            raise ConfigError(f"{label} is not valid JSON: line {error.lineno}, column {error.colno}: {error.msg}") from None
        except OSError as error:
            raise ConfigError(f"{label} cannot be read ({error.strerror or type(error).__name__})") from None
        if not isinstance(content, dict):
            raise ConfigError(f"{label} must hold a JSON object")
        if check_name and "name" in content and content["name"] != name:
            raise ConfigError(f"{label}: its name is {content['name']!r}, the name of the file is {name!r}")
        return content

    def _expand(self, node: Any) -> Any:
        """`${NAME}` in every string becomes the setting of that name; one that is not set stays as written."""
        if isinstance(node, str):
            def setting_or_reference(match) -> str:
                return self._settings.get(match.group(1)) or match.group(0)

            return _ENV_REFERENCE.sub(
                setting_or_reference,
                node,
            )
        if isinstance(node, list):
            return [self._expand(element) for element in node]
        if isinstance(node, dict):
            return {key: self._expand(element) for key, element in node.items()}
        return node
