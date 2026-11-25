import json
from typing import Dict, Optional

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
