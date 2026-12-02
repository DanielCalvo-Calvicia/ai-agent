from typing import Any, Dict, Sequence

from engine.domain.base_objects.step.value_objects.step_kind import StepKind
from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from session_runtime.application.runtime.llm.schemas.answer_schema import AnswerSchema


# Used by: `DashboardService`.
# Path: session_runtime/application/runtime/dashboard/dashboard_service.py
# Used for: The response schema of each step that asks a model for a structured answer, as the model is told it (the actions may name only the servers that can
# be used).
def schemas_view(snapshot: ConfigurationSnapshotDTO, answer_schema: AnswerSchema, server_names: Sequence[str]) -> Dict[str, Any]:
    """The response schema of each step that asks a model for a structured answer, as the model is told it (the actions may name only the servers that can be used). A step that
    runs code has none; a schema that cannot be built says why instead of failing the view."""
    schemas: Dict[str, Any] = {}
    for name in sorted(snapshot.configuration.steps):
        step = snapshot.configuration.steps[name]
        if step.answer is None:
            continue
        try:
            if step.kind is StepKind.LLM_PER_ACTION:
                schemas[name] = answer_schema.for_actions(step.answer.schema_file, server_names)
            elif step.kind is StepKind.LLM:
                schemas[name] = answer_schema.for_pieces(step.answer, server_names, ())
        except Exception as error:
            schemas[name] = {"error": type(error).__name__}
    return schemas
