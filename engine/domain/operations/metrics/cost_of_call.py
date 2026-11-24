from typing import Optional

from engine.domain.base_objects.llm._shared.value_objects.cost import CostUsd
from engine.domain.base_objects.model_set.value_objects.model_price import ModelPrice


def billed_output_tokens(prompt: int, completion: int, total: int) -> int:
    """The tokens billed as output: the answered ones plus the hidden thinking. Google reports the thinking only in the total (total - sent - answered)."""
    return max(completion, total - prompt)


def cost_of_call(price: Optional[ModelPrice], prompt: int, completion: int, total: int) -> Optional[CostUsd]:
    """What one call was billed in US dollars, from the price of its model (per million tokens). None when the model has no price: unknown, not free."""
    if price is None:
        return None
    return CostUsd((prompt * price.input_per_million + billed_output_tokens(
        prompt,
        completion,
        total,
    ) * price.output_per_million) / 1e6)
