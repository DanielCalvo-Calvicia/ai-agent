import copy
from typing import Any, Dict

from session_runtime.application.ports.outbound.resource_port import ResourcePort

SCHEMAS_ROOT = "schema/response"      # relative to the project root, read through the resource port


# Used by: `DashboardService`, `AnswerSchema`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/dashboard/dashboard_service.py, session_runtime/application/runtime/llm/schemas/answer_schema.py,
# session_runtime/application/selector/flow_builder.py
# Used for: A file of `schema/response/` through the resource port, read once.
class SchemaLoader:
    """A file of `schema/response/` through the resource port, read once. Each call returns its own copy, so a step that changes it (the server names of the
    actions) never changes what the next step reads."""

    _resources: ResourcePort
    _cache: Dict[str, Dict[str, Any]]

    def __init__(self, resources: ResourcePort) -> None:
        self._resources = resources
        self._cache = {}

    def load(self, file: str) -> Dict[str, Any]:
        """The whole file, relative to `schema/response/`. Raises OSError when it cannot be read and ValueError when it is not JSON."""
        if file not in self._cache:
            self._cache[file] = self._resources.read_json(f"{SCHEMAS_ROOT}/{file}")
        return copy.deepcopy(self._cache[file])
