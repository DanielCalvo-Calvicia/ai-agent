from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from engine.infrastructure.inbound.session_runtime_link.routes.platform_adapter import PlatformAdapter
from session_runtime.application.ports.outbound.prices_port import PricesPort


# Used by: `EngineLink`, `engine_link_of()`.
# Path: composition_root/containers/session_runtime/engine_link_container.py
# Used for: The prices of the models, asked of the engine's platform door on every call.
class PricesLinkAdapter(PricesPort):
    """The prices of the models, asked of the engine's platform door on every call. It holds no logic."""

    _platform: PlatformAdapter

    def __init__(self, platform: PlatformAdapter) -> None:
        self._platform = platform

    def price_list(self) -> PriceList:
        return self._platform.price_list()
