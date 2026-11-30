import json
import os
import re
import tempfile
from typing import Any, Dict, List, Optional

from engine.application.dtos.outbound.config import ConfigError

JSON_FOLDERS = {
    "profile": "profiles",
    "flow": "flows",
    "step": "step_defs",
    "model_set": "model_sets",
}
PRICE_LISTS = ("gemini_models", "other_models")
STATE_FIELDS_FILE = os.path.join("config", "state_fields.json")
SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


# Used by: `FileConfigSource`.
# Path: engine/infrastructure/outbound/config/file_config_source.py
# Used for: The files of the definitions that can change while the service runs, read, written and removed by kind and name: a profile, flow, step or model set
# is `<folder>/<name>.json`, an MCP server is a key of one of the files of `mcps/` ...
class DefinitionFiles:
    """The files of the definitions that can change while the service runs, read, written and removed by kind and name: a profile, flow, step or model set is
    `<folder>/<name>.json`, an MCP server is a key of one of the files of `mcps/` (the file that has it, or a new one with its name), a prompt is a text under `prompts/`, the
    catalog of the fields of the state is `config/state_fields.json` and a price list is `config/gemini_models.json` or `config/other_models.json`. A name that could leave its
    folder, or start with `_` (the loaders skip those), is refused. A file is written to a temporary file and moved into place, so a reader never sees half of it."""

    root: str

    def __init__(self, root: str) -> None:
        self.root = os.path.abspath(root)

    # ---------------------------------------------------------------------------------------------------------- read

    def read(self, kind: str, name: str) -> Optional[Any]:
        """The content of a definition (a JSON object, or the text of a prompt), or None when there is none of that name."""
        self._check_name(kind, name)
        if kind in JSON_FOLDERS or kind in ("state_fields", "price_list"):
            path = self._json_path(kind, name)
            if not os.path.isfile(path):
                return None
            return self._read_json(path)
        if kind == "prompt":
            path = self._prompt_path(name)
            if not os.path.isfile(path):
                return None
            with open(path, "r", encoding="utf-8") as file:
                return file.read()
        if kind == "mcp_server":
            for group in self._mcp_groups().values():
                if name in group:
                    return group[name]
            return None
        raise ConfigError(f"unknown kind of definition {kind!r}")

    def names(self, kind: str) -> List[str]:
        """The names of the definitions of a kind that exist, in order."""
        if kind in JSON_FOLDERS:
            return self._stems(os.path.join(self.root, JSON_FOLDERS[kind]))
        if kind == "state_fields":
            if os.path.isfile(os.path.join(self.root, STATE_FIELDS_FILE)):
                return ["state_fields"]
            return []
        if kind == "price_list":
            found = []
            for name in PRICE_LISTS:
                if os.path.isfile(os.path.join(self.root, "config", f"{name}.json")):
                    found.append(name)
            return found
        if kind == "prompt":
            return self._prompt_names()
        if kind == "mcp_server":
            found = []
            for group in self._mcp_groups().values():
                found.extend(group)
            return sorted(found)
        raise ConfigError(f"unknown kind of definition {kind!r}")

    # --------------------------------------------------------------------------------------------------------- write

    def write(self, kind: str, name: str, content: Any) -> None:
        """Writes a definition (adds it, or replaces it)."""
        self._check_name(kind, name)
        if kind == "prompt":
            if not isinstance(content, str):
                raise ConfigError("a prompt is a text")
            self._write_text(
                self._prompt_path(name),
                content,
            )
            return
        if not isinstance(content, dict):
            raise ConfigError(f"a definition of kind {kind!r} is a JSON object")
        if kind == "mcp_server":
            self._write_mcp_server(name, content)
            return
        self._write_text(
            self._json_path(kind, name),
            self._json_text(content),
        )

    def remove(self, kind: str, name: str) -> bool:
        """Removes a definition; False when there was none."""
        self._check_name(kind, name)
        if kind == "mcp_server":
            return self._remove_mcp_server(name)
        if kind == "prompt":
            path = self._prompt_path(name)
        else:
            path = self._json_path(kind, name)
        if not os.path.isfile(path):
            return False
        os.remove(path)
        return True

    # ------------------------------------------------------------------------------------------------------- private

    def _check_name(self, kind: str, name: str) -> None:
        if kind in ("state_fields",):
            if name != "state_fields":
                raise ConfigError("the catalog of the fields of the state is named `state_fields`")
            return
        if kind == "price_list":
            if name not in PRICE_LISTS:
                raise ConfigError(f"a price list is one of: {', '.join(PRICE_LISTS)}")
            return
        if kind == "prompt":
            if not isinstance(
                name,
                str,
            ) or not name.startswith("prompts/") or not name.endswith(".txt") or ".." in name.split("/") or "\\" in name:
                raise ConfigError("a prompt is named by its path under `prompts/`, ending in `.txt`")
            return
        if kind in JSON_FOLDERS or kind == "mcp_server":
            if not isinstance(name, str) or not SAFE_NAME.match(name):
                raise ConfigError("a name is letters, digits, `_` and `-`, up to 64, and does not start with `_` or `-`")
            return
        raise ConfigError(f"unknown kind of definition {kind!r}")

    def _json_path(self, kind: str, name: str) -> str:
        if kind == "state_fields":
            return os.path.join(self.root, STATE_FIELDS_FILE)
        if kind == "price_list":
            return os.path.join(self.root, "config", f"{name}.json")
        return os.path.join(self.root, JSON_FOLDERS[kind], f"{name}.json")

    def _prompt_path(self, name: str) -> str:
        path = os.path.abspath(os.path.join(
            self.root,
            *name.split("/"),
        ))
        if os.path.commonpath([self.root, path]) != self.root:
            raise ConfigError("a prompt must be a path inside the project")
        return path

    def _prompt_names(self) -> List[str]:
        found = []
        base = os.path.join(self.root, "prompts")
        for folder, _, files in os.walk(base):
            for file_name in files:
                if file_name.endswith(".txt"):
                    relative = os.path.relpath(
                        os.path.join(folder, file_name),
                        self.root,
                    ).replace(
                        os.sep,
                        "/",
                    )
                    found.append(relative)
        return sorted(found)

    @staticmethod
    def _stems(folder: str) -> List[str]:
        if not os.path.isdir(folder):
            return []
        stems = []
        for file_name in sorted(os.listdir(folder)):
            if file_name.endswith(".json") and not file_name.startswith("_"):
                stems.append(file_name[: -len(".json")])
        return stems

    @staticmethod
    def _read_json(path: str) -> Any:
        try:
            with open(path, "r", encoding="utf-8") as file:
                return json.load(file)
        except (OSError, ValueError) as error:
            raise ConfigError(f"{os.path.basename(path)} cannot be read ({type(error).__name__})") from None

    @staticmethod
    def _json_text(content: Any) -> str:
        return json.dumps(content, indent=2, ensure_ascii=False) + "\n"

    def _mcp_groups(self) -> Dict[str, Dict[str, Any]]:
        """`{file name: {server name: raw settings}}` of the files of `mcps/` that are JSON objects (a README or a file that is not JSON is left out)."""
        groups: Dict[str, Dict[str, Any]] = {}
        base = os.path.join(self.root, "mcps")
        if not os.path.isdir(base):
            return groups
        for file_name in sorted(os.listdir(base)):
            if not file_name.endswith(".json"):
                continue
            try:
                content = self._read_json(os.path.join(base, file_name))
            except ConfigError:
                continue
            if isinstance(content, dict):
                groups[file_name] = content
        return groups

    def _write_mcp_server(self, name: str, settings: Dict[str, Any]) -> None:
        for file_name, group in self._mcp_groups().items():
            if name in group:
                group[name] = settings
                self._write_text(
                    os.path.join(self.root, "mcps", file_name),
                    self._json_text(group),
                )
                return
        self._write_text(
            os.path.join(self.root, "mcps", f"{name}.json"),
            self._json_text({name: settings}),
        )

    def _remove_mcp_server(self, name: str) -> bool:
        for file_name, group in self._mcp_groups().items():
            if name not in group:
                continue
            del group[name]
            path = os.path.join(self.root, "mcps", file_name)
            if group:
                self._write_text(
                    path,
                    self._json_text(group),
                )
            else:
                os.remove(path)
            return True
        return False

    @staticmethod
    def _write_text(path: str, text: str) -> None:
        folder = os.path.dirname(path)
        os.makedirs(folder, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(dir=folder, prefix=".definition-", suffix=".tmp")
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as file:
                file.write(text)
            os.replace(temporary, path)
        except BaseException:
            if os.path.exists(temporary):
                os.remove(temporary)
            raise
