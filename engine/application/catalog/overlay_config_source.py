from typing import Any, List, Optional

from engine.application.dtos.outbound.config import ConfigError, Loaded
from engine.application.ports.outbound.config_source_port import ConfigSourcePort


# Used by: `DefinitionsService`.
# Path: engine/application/catalog/definitions_service.py
# Used for: A configuration source that is another one with ONE definition added, replaced or removed, held in memory: nothing is written.
class OverlayConfigSource(ConfigSourcePort):
    """A configuration source that is another one with ONE definition added, replaced or removed, held in memory: nothing is written. It is what a candidate definition is
    assembled over, so it is checked with the same rules as the files before any file changes. `content` is the new content of the definition, or None to remove it. The base is
    never changed; the definitions of the base are read through it."""

    _base: ConfigSourcePort
    _kind: str
    _name: str
    _content: Optional[Any]

    def __init__(self, base: ConfigSourcePort, kind: str, name: str, content: Optional[Any]) -> None:
        self._base = base
        self._kind = kind
        self._name = name
        self._content = content

    def _changed(self, loaded: Loaded, kind: str) -> Loaded:
        items = dict(loaded.items)
        errors = dict(loaded.errors)
        if self._kind == kind:
            errors.pop(self._name, None)
            if self._content is None:
                items.pop(self._name, None)
            else:
                items[self._name] = self._content
        return Loaded(items=items, errors=errors)

    def load_profiles(self) -> Loaded:
        return self._changed(
            self._base.load_profiles(),
            "profile",
        )

    def load_flows(self) -> Loaded:
        return self._changed(
            self._base.load_flows(),
            "flow",
        )

    def load_step_defs(self) -> Loaded:
        return self._changed(
            self._base.load_step_defs(),
            "step",
        )

    def load_model_sets(self) -> Loaded:
        return self._changed(
            self._base.load_model_sets(),
            "model_set",
        )

    def load_mcp_servers(self) -> Loaded:
        return self._changed(
            self._base.load_mcp_servers(),
            "mcp_server",
        )

    def load_state_fields(self) -> Loaded:
        loaded = self._base.load_state_fields()
        if self._kind != "state_fields":
            return loaded
        if self._content is None:
            return Loaded()
        fields = None
        if isinstance(self._content, dict):
            fields = self._content.get("fields")
        if not isinstance(fields, dict):
            return Loaded(errors={"state_fields": "config/state_fields.json must hold an object `fields`"})
        return Loaded(items=dict(fields))

    def load_prompt(self, name: str) -> str:
        if self._kind == "prompt" and name == self._name:
            if self._content is None:
                raise ConfigError(f"{name}: the prompt cannot be read (it is being removed)")
            return self._content
        return self._base.load_prompt(name)

    def fingerprint(self) -> str:
        return self._base.fingerprint()

    def read_definition(self, kind: str, name: str) -> Optional[Any]:
        if kind == self._kind and name == self._name:
            return self._content
        return self._base.read_definition(kind, name)

    def list_definitions(self, kind: str) -> List[str]:
        names = list(self._base.list_definitions(kind))
        if kind == self._kind:
            if self._content is None and self._name in names:
                names.remove(self._name)
            elif self._content is not None and self._name not in names:
                names.append(self._name)
        return names

    def write_definition(self, kind: str, name: str, content: Any) -> None:
        raise ConfigError("a candidate definition is not written")

    def remove_definition(self, kind: str, name: str) -> bool:
        raise ConfigError("a candidate definition is not removed")

