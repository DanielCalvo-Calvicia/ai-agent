from dataclasses import dataclass
from typing import Any, Dict, Mapping

from engine.domain.base_objects.llm.request.response_format.value_objects.json_schema import JsonSchema
from engine.domain.base_objects.llm.request.response_format.value_objects.schema_name import SchemaName


# Used by: `request_of()`, `Request`, `RequestBuilder`, `StepCaller`, `AnswerCheckerPrompt`; the tests also use it.
# Path: engine/application/mappers/inbound/model_call/model_call_mappers.py, engine/domain/base_objects/llm/request/request.py,
# session_runtime/application/runtime/llm/request_builder.py, session_runtime/application/runtime/llm/step_caller.py,
# session_runtime/application/runtime/steps/runtime_prompts/answer_checker_prompt.py
# Used for: A structured answer: the model must answer with a JSON object that follows this schema.
@dataclass(frozen=True)
class ResponseFormat:
    """A structured answer: the model must answer with a JSON object that follows this schema. A call with no ResponseFormat answers in plain text."""
    name: SchemaName
    schema: JsonSchema

    @classmethod
    def of(cls, name: str, schema: Mapping[str, Any]) -> "ResponseFormat":
        return cls(
            SchemaName(name),
            JsonSchema(schema),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "json_schema",
            "json_schema": {
                "name": self.name.value,
                "schema": self.schema.value,
            },
        }
