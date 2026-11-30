from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from session_runtime.application.ports.outbound.prices_port import PricesPort


class FixedPrices(PricesPort):
    """A price list that is always the one it was given, which a test may replace while it runs (the runtime reads it on every message)."""

    prices: PriceList

    def __init__(self, prices: PriceList) -> None:
        self.prices = prices

    def price_list(self) -> PriceList:
        return self.prices
