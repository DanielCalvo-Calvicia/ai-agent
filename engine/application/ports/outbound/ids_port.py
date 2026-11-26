from abc import ABC, abstractmethod


# Used by: `PlatformContainer`, `new_ids()`, `new_platform_adapter()`, `PlatformService`, `UuidIds`; the tests also use it.
# Path: composition_root/containers/engine/platform_container.py, composition_root/dependencies/engine/ids_dependencies.py,
# composition_root/dependencies/engine/session_runtime_link_dependencies.py, engine/application/services/platform/platform_service.py,
# engine/infrastructure/outbound/ids/uuid_ids.py
# Used for: Makes the ids the service hands out, so a test can know them.
class IdsPort(ABC):
    """Makes the ids the service hands out, so a test can know them."""

    @abstractmethod
    def new_session_id(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def new_pause_id(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def new_trace_id(self) -> str:
        """The id of a message in the usage report, when the request carries none."""
        raise NotImplementedError

    @abstractmethod
    def new_request_id(self) -> str:
        """The short id of one LLM call in the metrics."""
        raise NotImplementedError
