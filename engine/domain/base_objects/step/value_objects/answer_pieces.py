from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.step.value_objects.answer_piece import AnswerPiece

ANSWER_KEYS = ("pieces", "required", "schema_file")


# Used by: `Step`, `AnswerSchema`; the tests also use it.
# Path: engine/domain/base_objects/step/step.py, session_runtime/application/runtime/llm/schemas/answer_schema.py
# Used for: What a step's answer is made of (`answer` of its declaration): pieces of `schema/response/` (and which of them are `required`), or one whole
# `schema_file` (the actions schema of the steps run once per action).
@dataclass(frozen=True)
class AnswerPieces:
    """What a step's answer is made of (`answer` of its declaration): pieces of `schema/response/` (and which of them are `required`), or one whole
    `schema_file` (the actions schema of the steps run once per action). One form or the other, never both.

    That the files and keys exist is the application's check (it reads `schema/response/`).
    """
    pieces: Tuple[AnswerPiece, ...] = ()
    required: Tuple[str, ...] = ()
    schema_file: Optional[str] = None

    def __post_init__(self) -> None:
        pieces = tuple(self.pieces)
        if self.schema_file is not None:
            if pieces or self.required:
                raise InvalidValue("answer: use `pieces` and `required`, or a `schema_file`, not both.")
            if not isinstance(self.schema_file, str) or not self.schema_file.strip():
                raise InvalidValue("answer.schema_file must be the name of a schema file of schema/response/.")
        else:
            if not pieces:
                raise InvalidValue('answer.pieces must be a list of pieces of schema/response/ ({"name", "file", "key"}), or give a schema_file.')
            names = [piece.name for piece in pieces]
            if len(set(names)) != len(names):
                raise InvalidValue(f"answer.pieces: a piece is named twice: {names}")
            required = tuple(self.required)
            if not isinstance(
                self.required,
                (list, tuple),
            ) or any(required_name not in names for required_name in required):
                raise InvalidValue(f"answer.required must name pieces of the answer. Pieces: {', '.join(names)}")
            object.__setattr__(self, "required", required)
        object.__setattr__(self, "pieces", pieces)

    @property
    def names(self) -> List[str]:
        return [piece.name for piece in self.pieces]

    @classmethod
    def from_dict(cls, definition: Mapping[str, Any]) -> "AnswerPieces":
        if not isinstance(definition, Mapping):
            raise InvalidValue("answer must be an object")
        unknown = [key for key in definition if key not in ANSWER_KEYS]
        if unknown:
            raise InvalidValue(f"answer: unknown key {unknown[0]!r}. Keys: {', '.join(ANSWER_KEYS)}")
        if "schema_file" in definition:
            return cls(
                schema_file=definition["schema_file"],
                pieces=tuple(definition.get("pieces") or ()),
                required=tuple(definition.get("required") or ()),
            )
        pieces = definition.get("pieces")
        if not isinstance(pieces, (list, tuple)):
            raise InvalidValue('answer.pieces must be a list of pieces of schema/response/ ({"name", "file", "key"})')
        return cls(
            pieces=tuple(AnswerPiece.from_dict(piece) for piece in pieces),
            required=definition.get("required"),
        )

    def to_dict(self) -> Dict[str, Any]:
        if self.schema_file is not None:
            return {"schema_file": self.schema_file}
        return {
            "required": list(self.required),
            "pieces": [piece.to_dict() for piece in self.pieces],
        }
