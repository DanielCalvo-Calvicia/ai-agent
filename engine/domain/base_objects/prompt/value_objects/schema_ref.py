from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `AnswerPiece`; the tests also use it.
# Path: engine/domain/base_objects/step/value_objects/answer_piece.py
# Used for: A schema property a step uses: the file (relative to schema/response/) and the top-level key inside it.
@dataclass(frozen=True)
class SchemaRef:
    """A schema property a step uses: the file (relative to schema/response/) and the top-level key inside it."""
    file: str
    key: str

    def __post_init__(self) -> None:
        for name in ("file", "key"):
            reference_text = getattr(self, name)
            if not isinstance(reference_text, str) or not reference_text.strip():
                raise InvalidValue(f"The {name} of a schema reference must be a text that is not blank.")
