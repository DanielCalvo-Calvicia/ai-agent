from shared_logging import get_logger

from engine.application.ports.outbound.resource_port import ResourcePort
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList

logger = get_logger(__name__)

PRICE_FILES = ("config/gemini_models.json", "config/other_models.json")


# Used by: `PlatformService`, `ProfileRuns`, `main_packs()`; the tests also use it.
# Path: engine/application/services/platform/platform_service.py, scripts/run_profile.py
# Used for: What every model the service knows costs (USD per 1M tokens), read from the price files of `config/` through the resource port.
class PriceListLoader:
    """What every model the service knows costs (USD per 1M tokens), read from the price files of `config/` through the resource port. A file that is missing
    or has a bad entry is left out with a warning (the old loader skipped it silently): the calls of its models then have no cost (None), not a free one."""

    _resources: ResourcePort

    def __init__(self, resources: ResourcePort) -> None:
        self._resources = resources

    def load(self) -> PriceList:
        prices = PriceList()
        for file in PRICE_FILES:
            try:
                prices = prices.merged_with(PriceList.from_dict(self._resources.read_json(file)))
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                logger.warning("A price file could not be used, its models have no cost", file=file)
        return prices
