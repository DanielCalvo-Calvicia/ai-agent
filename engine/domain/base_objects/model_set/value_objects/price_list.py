from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.model_set.value_objects.model_price import ModelPrice


# Used by: `DefinitionsService`, `PlatformPort`, `PriceListLoader`, `PlatformService`, `PlatformAdapter`, `ProfileRuns`, `PricesPort`, `MessageMetrics`,
# `PricesLinkAdapter`; the tests also use it.
# Path: engine/application/catalog/definitions_service.py, engine/application/ports/inbound/platform_port.py,
# engine/application/services/files/price_list_loader.py, engine/application/services/platform/platform_service.py,
# engine/infrastructure/inbound/session_runtime_link/routes/platform_adapter.py, scripts/run_profile.py,
# session_runtime/application/ports/outbound/prices_port.py, session_runtime/application/runtime/metrics/message_metrics.py and 1 more files
# Used for: The price of every model the service knows, by model id.
@dataclass(frozen=True)
class PriceList:
    """The price of every model the service knows, by model id. A model with no price has no cost (None), not a free one."""
    prices: Mapping[str, ModelPrice] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if any(not isinstance(model_id, str) or not model_id.strip() for model_id in self.prices):
            raise InvalidValue("A price list is by model id, a text that is not blank.")
        object.__setattr__(
            self,
            "prices",
            dict(self.prices),
        )

    def price_of(self, model_id: str) -> Optional[ModelPrice]:
        return self.prices.get(model_id)

    def __contains__(self, model_id: object) -> bool:
        return model_id in self.prices

    def __len__(self) -> int:
        return len(self.prices)

    @classmethod
    def from_dict(cls, file_content: Mapping[str, Any]) -> "PriceList":
        """From a file of `config/` (`gemini_models.json`, `other_models.json`): its `models` is a list of entries with an `id`, an `input` and an `output`."""
        prices: Dict[str, ModelPrice] = {}
        for entry in file_content.get("models", []):
            model_id = entry.get("id")
            if not isinstance(model_id, str) or not model_id.strip():
                raise InvalidValue(f"a price entry needs an id: {dict(entry)!r}")
            prices[model_id] = ModelPrice.from_entry(entry)
        return cls(prices)

    def merged_with(self, other: "PriceList") -> "PriceList":
        """The prices of both lists; for a model in both, the other list's price."""
        return PriceList({**self.prices, **other.prices})
