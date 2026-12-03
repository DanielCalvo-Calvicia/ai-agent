from typing import Any, Dict, Sequence

from session_runtime.application.runtime.llm.schemas.schema_loader import SchemaLoader
from engine.domain.base_objects.step.value_objects.answer_pieces import AnswerPieces


ACTIONS_SCHEMA_FILE = "general/actions/actions.schema.json"      # every step that plans or processes actions names it in its declaration


# Used by: `DashboardService`, `schemas_view()`, `StepCaller`, `AnswerCheckerPrompt`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/dashboard/dashboard_service.py, session_runtime/application/runtime/dashboard/helpers/schema_views.py,
# session_runtime/application/runtime/llm/step_caller.py, session_runtime/application/runtime/steps/runtime_prompts/answer_checker_prompt.py,
# session_runtime/application/selector/flow_builder.py
# Used for: The JSON schema of the whole answer a step must give, built from the pieces of `schema/response/` its declaration names (or from the actions
# schema).
class AnswerSchema:
    """The JSON schema of the whole answer a step must give, built from the pieces of `schema/response/` its declaration names (or from the actions schema)."""

    _loader: SchemaLoader

    def __init__(self, loader: SchemaLoader) -> None:
        self._loader = loader

    @staticmethod
    def object_of(required: Sequence[str], properties: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """An object with these properties. A property that carries its own `$defs` (the actions) gets them moved to the root, because its `$ref: #/$defs/...`
        pointers are resolved from the root of the schema."""
        definitions: Dict[str, Any] = {}
        root_properties: Dict[str, Any] = {}
        for name, schema in properties.items():
            schema = dict(schema)
            definitions.update(schema.pop("$defs", {}))
            root_properties[name] = schema
        root: Dict[str, Any] = {
            "type": "object",
            "required": list(required),
            "properties": root_properties,
        }
        if definitions:
            root["$defs"] = definitions
        return root

    def for_pieces(self, answer: AnswerPieces, server_names: Sequence[str] = (), read_only_server_names: Sequence[str] = ()) -> Dict[str, Any]:
        """The schema of a step that answers with pieces. The piece that names the MCP servers (the actions) may name only the servers the step may use, or only
        those with a read-only tool when its declaration says `read_only` (the fast flow has no safety gate, ADR-019)."""
        properties: Dict[str, Dict[str, Any]] = {}
        for piece in answer.pieces:
            if piece.mcp_servers:
                names = server_names
                if piece.mcp_servers == "read_only":
                    names = read_only_server_names
                properties[piece.name] = self.actions(names, piece.schema.file)
            else:
                properties[piece.name] = self._loader.load(piece.schema.file)[piece.schema.key]
        return self.object_of(answer.required, properties)

    def for_actions(self, schema_file: str, server_names: Sequence[str] = ()) -> Dict[str, Any]:
        """The schema of a step run once per action: an object with the actions."""
        return self.object_of(
            ["actions"],
            {"actions": self.actions(server_names, schema_file)},
        )

    def actions(self, server_names: Sequence[str] = (), file: str = ACTIONS_SCHEMA_FILE) -> Dict[str, Any]:
        """The actions schema. With MCP servers, `mcp_context.server_id` may only be "" (not an MCP action) or the name of one of them; without servers it stays a
        plain string."""
        schema = self._loader.load(file)
        if server_names:
            server_id = schema["$defs"]["action"]["properties"]["mcp_context"]["properties"]["server_id"]
            server_id["enum"] = [""] + list(server_names)
        return schema
