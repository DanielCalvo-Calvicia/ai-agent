import threading
from typing import Union, Optional

from shared_logging import get_logger

from engine.application.catalog.configuration_service import ConfigurationService
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.application.ports.outbound.pack_source_port import PackSourcePort

logger = get_logger(__name__)

DEFAULT_INTERVAL_SECONDS = 5.0


# Used by: `config_watcher()`, `new_config_watcher()`; the tests also use it.
# Path: composition_root/containers/engine/configuration_container.py, composition_root/dependencies/engine/watcher_dependencies.py
# Used for: Compares the fingerprint of the configuration source on an interval and asks for a reload when it changed.
class ConfigWatchHandler:
    """Compares the fingerprint of the configuration source on an interval and asks for a reload when it changed. It starts only when `AI_AGENT_WATCH_CONFIG=1`. A refused or
    failed reload is logged and the watcher goes on; the fingerprint it saw is remembered, so a broken file is not reloaded again until it changes."""

    _source: Union[ConfigSourcePort, PackSourcePort]
    _service: ConfigurationService
    _interval: float
    _last_fingerprint: str
    _stop: threading.Event
    _thread: Optional[threading.Thread]

    def __init__(self, source: Union[ConfigSourcePort, PackSourcePort], service: ConfigurationService, interval_seconds: float = DEFAULT_INTERVAL_SECONDS) -> None:
        self._source = source
        self._service = service
        self._interval = interval_seconds
        self._last_fingerprint = service.current().fingerprint
        self._stop = threading.Event()
        self._thread = None

    def check_once(self) -> bool:
        """One comparison: reloads when the fingerprint changed since the last one seen. True when a reload was asked for."""
        try:
            fingerprint = self._source.fingerprint()
            if fingerprint == self._last_fingerprint:
                return False
            self._last_fingerprint = fingerprint
            outcome = self._service.reload()
            logger.info(
                "Configuration change seen",
                status=outcome.status.value,
                version=outcome.version,
            )
            return True
        except Exception as error:
            logger.error(
                "Watching the configuration failed",
                error_type=type(error).__name__,
            )
            return False

    def start(self) -> None:
        if self._thread is not None:
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run,
            name="config-watcher",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        self._thread = None
        if thread is not None:
            thread.join(timeout=self._interval + 1)

    def _run(self) -> None:
        while not self._stop.wait(self._interval):
            self.check_once()
