from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Union

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects._shared.value_objects.non_blank_text import NonBlankText
from engine.domain.base_objects.prompt.value_objects.schema_ref import SchemaRef

PIECE_KEYS = ("name", "file", "key", "mcp_servers")
READ_ONLY_SERVERS = "read_only"      # the one text `mcp_servers` may be, besides true


# Used by: `AnswerPieces`; the tests also use it.
# Path: engine/domain/base_objects/step/value_objects/answer_pieces.py
# Used for: One part of the answer of an LLM step: the name it has in the answer and the property of `schema/response/` it is (a file and a key in it).
@dataclass(frozen=True)
class AnswerPiece:
    """One part of the answer of an LLM step: the name it has in the answer and the property of `schema/response/` it is (a file and a key in it).

    `mcp_servers` is set on the piece whose schema must name the MCP servers (the actions): true for every server the step may use, `"read_only"`
    for those with a tool that changes nothing.
    """
    name: str
    schema: SchemaRef
    mcp_servers: Optional[Union[bool, str]] = None

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise InvalidValue("answer.pieces: a piece needs a name.")
        if self.mcp_servers not in (None, True, READ_ONLY_SERVERS):
            raise InvalidValue(f"answer.pieces: mcp_servers must be true or {READ_ONLY_SERVERS!r}, not {self.mcp_servers!r}.")

    @classmethod
    def from_dict(cls, definition: Mapping[str, Any]) -> "AnswerPiece":
        """From a piece of `answer.pieces`: `name` and `file` are needed, `key` is the name when it is left out."""
        if not isinstance(definition, Mapping) or set(definition) - set(PIECE_KEYS):
            raise InvalidValue('answer.pieces: a piece must be {"name", "file", "key"} (and `mcp_servers` where the servers are named).')
        name, file = definition.get("name"), definition.get("file")
        if not isinstance(name, str) or not isinstance(file, str):
            raise InvalidValue('answer.pieces: a piece must be {"name", "file", "key"}.')
        return cls(
            name,
            SchemaRef(
                file,
                definition.get("key", name),
            ),
            definition.get("mcp_servers") or None,
        )

    def to_dict(self) -> Dict[str, Any]:
        definition: Dict[str, Any] = {
            "name": self.name,
            "file": self.schema.file,
            "key": self.schema.key,
        }
        if self.mcp_servers is not None:
            definition["mcp_servers"] = self.mcp_servers
        return definition
