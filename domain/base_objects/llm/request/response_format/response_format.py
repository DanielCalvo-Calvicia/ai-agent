from dataclasses import dataclass
from typing import Any, Dict, Mapping

from domain.base_objects.llm.request.response_format.value_objects.json_schema import JsonSchema
from domain.base_objects.llm.request.response_format.value_objects.schema_name import SchemaName


@dataclass(frozen=True)
class ResponseFormat:
    """A structured answer: the model must answer with a JSON object that follows this schema. A call with no ResponseFormat answers in plain text."""
    name: SchemaName
    schema: JsonSchema

    @classmethod
    def of(cls, name: str, schema: Mapping[str, Any]) -> "ResponseFormat":
        return cls(SchemaName(name), JsonSchema(schema))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "json_schema",
            "json_schema": {
                "name": self.name.value,
                "schema": self.schema.value,
            },
        }
