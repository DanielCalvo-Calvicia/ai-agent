from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, Mapping

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `scope_of()`, `Flow`, `StepRef`, `ToolScope`, `Profile`, `FlowOverride`, `StepOverride`, `Step`, `check_tool_names()`, `ToolScopes`; the tests also
# use it.
# Path: engine/application/mappers/inbound/tools/tool_mappers.py, engine/domain/base_objects/flow/flow.py,
# engine/domain/base_objects/flow/value_objects/step_ref.py, engine/domain/base_objects/mcp/value_objects/tool_scope.py,
# engine/domain/base_objects/profile/profile.py, engine/domain/base_objects/profile/value_objects/flow_override.py,
# engine/domain/base_objects/profile/value_objects/step_override.py, engine/domain/base_objects/step/step.py and 2 more files
# Used for: Which tools ONE level allows (a profile, a flow, a step: PR-005 section 5, T-05.13): whole servers and/or single tools.
@dataclass(frozen=True)
class ToolLimit:
    """Which tools ONE level allows (a profile, a flow, a step: PR-005 section 5, T-05.13): whole servers and/or single tools.

    A tool is written `server.tool`, or as a bare name that is the tool of whichever server has it. A level that names nothing sets no limit
    (it is not a ToolLimit at all); a level that names an empty list allows no tool. The tools a step may use are those every level that is set allows.
    """
    servers: FrozenSet[str] = frozenset()
    tools: FrozenSet[str] = frozenset()

    def __post_init__(self) -> None:
        for name in ("servers", "tools"):
            names = getattr(self, name)
            if any(not isinstance(tool_name, str) or not tool_name.strip() for tool_name in names):
                raise InvalidValue(f"The {name} of a tool limit are names that are not blank.")
            object.__setattr__(
                self,
                name,
                frozenset(names),
            )

    @classmethod
    def of(cls, definition: Mapping[str, Any]) -> "ToolLimit":
        """From the `tools` object of a level: `{"servers": [...], "tools": [...]}`, each part optional."""
        unknown = [key for key in definition if key not in ("servers", "tools")]
        if unknown:
            raise InvalidValue(f"The tools of a level have the key {unknown[0]!r}, which is not one of: servers, tools.")
        parts = {}
        for name in ("servers", "tools"):
            listed_names = definition.get(name) or ()
            if isinstance(
                listed_names,
                str,
            ) or not isinstance(
                listed_names,
                (list, tuple, set, frozenset),
            ):
                raise InvalidValue(f"The {name} of a tool limit must be a list of names, not {listed_names!r}.")
            parts[name] = listed_names
        return cls(
            frozenset(parts["servers"]),
            frozenset(parts["tools"]),
        )

    @classmethod
    def from_value(cls, written: Any) -> "ToolLimit":
        """From what a file writes under `tools`: an object. Anything else (a text, a list) is refused, never read as no limit."""
        if not isinstance(written, Mapping):
            raise InvalidValue(f"tools must be an object with `servers` and `tools`, not {written!r}.")
        return cls.of(written)

    def to_dict(self) -> Dict[str, Any]:
        """As a file writes it: `tools` only when there are some; `servers` when there are some or when nothing at all is allowed (`{"servers": []}`)."""
        definition: Dict[str, Any] = {}
        if self.servers or not self.tools:
            definition["servers"] = sorted(self.servers)
        if self.tools:
            definition["tools"] = sorted(self.tools)
        return definition

    def allows(self, server: str, tool: str) -> bool:
        return server in self.servers or tool in self.tools or f"{server}.{tool}" in self.tools

    def may_use(self, server: str) -> bool:
        """Whether some tool of the server can be allowed (a bare tool name may belong to any server)."""
        return server in self.servers or any("." not in name or name.startswith(f"{server}.") for name in self.tools)
