from abc import ABC, abstractmethod

from engine.domain.base_objects.model_set.value_objects.price_list import PriceList


# Used by: `new_session_service()`, `MessageService`, `PricesLinkAdapter`; the tests also use it.
# Path: composition_root/dependencies/session_runtime/session_dependencies.py, session_runtime/application/runtime/session/message_service.py,
# session_runtime/infrastructure/outbound/engine_link/prices_adapter.py
# Used for: What the models the service knows cost (USD per 1M tokens), as the runtime reads them for the metrics of a message: read again on every message,
# because a price list can change while the service runs.
class PricesPort(ABC):
    """What the models the service knows cost (USD per 1M tokens), as the runtime reads them for the metrics of a message: read again on every message, because a price list can
    change while the service runs."""

    @abstractmethod
    def price_list(self) -> PriceList:
        raise NotImplementedError
