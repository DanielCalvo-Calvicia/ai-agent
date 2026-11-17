import math
from dataclasses import dataclass
from typing import Any, Mapping

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class ModelPrice:
    """What a model costs, in US dollars per million tokens: one price for what is sent and one for what is written. Zero or more, finite.

    The files of `config/` also carry notes, ratings and (for the models that think) how many tokens are billed per visible output token;
    that is for the cost tables, not for the cost of a call, and is not here.
    """
    input_per_million: float
    output_per_million: float

    def __post_init__(self) -> None:
        for name in ("input_per_million", "output_per_million"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise InvalidValue(f"{name} must be a finite number of zero or more, not {value!r}.")

    @classmethod
    def from_entry(cls, entry: Mapping[str, Any]) -> "ModelPrice":
        """From the `input` and `output` of an entry of `config/gemini_models.json` or `config/other_models.json` (a number or a text of one)."""
        try:
            return cls(float(entry["input"]), float(entry["output"]))
        except (KeyError, TypeError, ValueError):
            raise InvalidValue(f"a price needs a number `input` and a number `output`, not {dict(entry)!r}") from None
