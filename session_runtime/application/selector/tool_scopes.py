from typing import List, Optional, Sequence

from engine.domain.base_objects.mcp.value_objects.tool_scope import ToolScope
from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.application.runtime.tools.scoped_tools import ScopedTools
from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.mcp.value_objects.tool_limit import ToolLimit
from engine.domain.base_objects.profile.profile import Profile


# Used by: `ProfileTables`, `mcp_view()`, `FlowBuilder`; the tests also use it.
# Path: scripts/tables/profile_tables.py, session_runtime/application/runtime/dashboard/helpers/mcp_views.py,
# session_runtime/application/selector/flow_builder.py
# Used for: The tools a step of a flow may use for one profile (PR-005 section 5, T-05.13): those that EVERY level that is set allows.
class ToolScopes:
    """The tools a step of a flow may use for one profile (PR-005 section 5, T-05.13): those that EVERY level that is set allows. The levels, in order: the
    profile's `tools`, its `flows.<flow>.tools`, the flow file's `tools`, the `tools` of the step in the flow file, and the profile's `overrides.<step>.tools`.
    A level that sets nothing adds no limit. It was the `scope_of` of the old Pipeline and `scoped()` of `scoped_tools.py`."""

    _profile: Profile
    _flow: Flow

    def __init__(self, profile: Profile, flow: Flow) -> None:
        self._profile = profile
        self._flow = flow

    def scope_of(self, step: Optional[str] = None) -> ToolScope:
        """The scope of one step, or of the whole flow when `step` is None (the steps then add nothing)."""
        flow_change = self._profile.flows.get(self._flow.name.value)
        levels: List[Optional[ToolLimit]] = [
            self._profile.tools,
            flow_change.tools if flow_change is not None else None,
            self._flow.tools,
        ]
        if step is not None:
            ref = next((entry for entry in self._flow.steps if entry.step.value == step), None)
            override = self._profile.overrides.get(step)
            levels += [
                ref.tools if ref is not None else None,
                override.tools if override is not None else None,
            ]
        return ToolScope(tuple(level for level in levels if level is not None))

    def server_names(self, names: Sequence[str], step: Optional[str] = None) -> List[str]:
        """Of the configured servers, those the scope of the step may use (a server with no tool the scope can allow is left out)."""
        scope = self.scope_of(step)
        return [name for name in names if scope.may_use(name)]

    def tools_for(self, inner: Optional[ToolsPort], step: Optional[str] = None) -> Optional[ToolsPort]:
        """The tools port a step is built with: the one it was given when the scope sets no limit, else a `ScopedTools` over it. None without a port."""
        if inner is None:
            return None
        scope = self.scope_of(step)
        return inner if scope.unlimited else ScopedTools(inner, scope)
