import json
from typing import Any, Dict, List, Optional

from engine.application.dtos.outbound.config import ConfigError, Loaded
from engine.application.ports.outbound.config_source_port import ConfigSourcePort

KINDS = ("profiles", "flows", "step_defs", "model_sets", "mcp_servers", "state_fields")


class FakeConfigSource(ConfigSourcePort):
    """A configuration in memory: `items` by kind (name -> the parsed file), `errors` by kind (name -> what is wrong) and the prompts by name."""

    items: Dict[str, Dict[str, dict]]
    errors: Dict[str, Dict[str, str]]
    prompts: Dict[str, str]

    def __init__(self, items: Optional[Dict[str, Dict[str, dict]]] = None, errors: Optional[Dict[str, Dict[str, str]]] = None,
                 prompts: Optional[Dict[str, str]] = None) -> None:
        given_items = items or {}
        given_errors = errors or {}
        self.items = {kind: dict(given_items.get(kind, {})) for kind in KINDS}
        self.errors = {kind: dict(given_errors.get(kind, {})) for kind in KINDS}
        self.prompts = dict(prompts or {})

    def _loaded(self, kind: str) -> Loaded:
        return Loaded(
            items=dict(self.items[kind]),
            errors=dict(self.errors[kind]),
        )

    def load_profiles(self) -> Loaded:
        return self._loaded("profiles")

    def load_flows(self) -> Loaded:
        return self._loaded("flows")

    def load_step_defs(self) -> Loaded:
        return self._loaded("step_defs")

    def load_model_sets(self) -> Loaded:
        return self._loaded("model_sets")

    def load_mcp_servers(self) -> Loaded:
        return self._loaded("mcp_servers")

    def load_state_fields(self) -> Loaded:
        return self._loaded("state_fields")

    _KIND_TO_ITEMS = {
        "profile": "profiles",
        "flow": "flows",
        "step": "step_defs",
        "model_set": "model_sets",
        "mcp_server": "mcp_servers",
    }

    def read_definition(self, kind: str, name: str) -> Any:
        if kind == "prompt":
            return self.prompts.get(name)
        if kind == "state_fields":
            if self.items["state_fields"]:
                return {"fields": dict(self.items["state_fields"])}
            return None
        return self.items[self._KIND_TO_ITEMS[kind]].get(name)

    def list_definitions(self, kind: str) -> List[str]:
        if kind == "prompt":
            return sorted(self.prompts)
        if kind == "state_fields":
            return ["state_fields"] if self.items["state_fields"] else []
        return sorted(self.items[self._KIND_TO_ITEMS[kind]])

    def write_definition(self, kind: str, name: str, content: Any) -> None:
        if kind == "prompt":
            self.prompts[name] = content
        elif kind == "state_fields":
            self.items["state_fields"] = dict(content["fields"])
        else:
            self.items[self._KIND_TO_ITEMS[kind]][name] = content

    def remove_definition(self, kind: str, name: str) -> bool:
        if kind == "prompt":
            return self.prompts.pop(name, None) is not None
        if kind == "state_fields":
            existed = bool(self.items["state_fields"])
            self.items["state_fields"] = {}
            return existed
        return self.items[self._KIND_TO_ITEMS[kind]].pop(name, None) is not None

    def fingerprint(self) -> str:
        return json.dumps(
            [self.items, self.errors, self.prompts],
            sort_keys=True,
            default=str,
        )

    def load_prompt(self, name: str) -> str:
        if name not in self.prompts:
            raise ConfigError(f"{name}: the prompt cannot be read (no such file)")
        return self.prompts[name]
