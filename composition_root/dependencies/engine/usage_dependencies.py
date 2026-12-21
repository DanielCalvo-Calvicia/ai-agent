from typing import Optional

from engine.application.ports.outbound.settings_port import SettingsPort
from engine.application.ports.outbound.usage_reporter_port import UsageReporterPort
from engine.infrastructure.outbound.usage.langfuse import DEFAULT_HOST, LangfuseUsageReporter
from shared_logging import get_logger

logger = get_logger(__name__)

BACKEND_SETTING = "AI_AGENT_LANGFUSE_BACKEND"
TELEMETRY_BACKEND = "telemetry"


def new_usage_reporter(settings: SettingsPort) -> Optional[UsageReporterPort]:
    """The Langfuse reporter, or None unless the `LANGFUSE_*` keys are set.

    By default it is the simple reporter (`langfuse.py`). With `AI_AGENT_LANGFUSE_BACKEND=telemetry` it is the one that
    sends through the vendored `telemetry` library (development and testing stage).
    """
    backend = (settings.get(BACKEND_SETTING) or "").strip().lower()
    if backend == TELEMETRY_BACKEND:
        return new_telemetry_usage_reporter(settings)
    return LangfuseUsageReporter.from_settings(settings)


def new_telemetry_usage_reporter(settings: SettingsPort) -> Optional[UsageReporterPort]:
    """The reporter that uses the `telemetry` library, or None when the keys are not set or the library cannot be built.

    The library is imported here, not at the top of the module, so a service that does not choose it never imports it.
    """
    public_key = settings.get("LANGFUSE_PUBLIC_KEY") or ""
    secret_key = settings.get("LANGFUSE_SECRET_KEY") or ""
    if not public_key or not secret_key:
        return None
    try:
        from engine.infrastructure.outbound.usage.telemetry_langfuse import TelemetryUsageReporter, build_core

        core = build_core(
            public_key,
            secret_key,
            settings.get("LANGFUSE_HOST") or DEFAULT_HOST,
            settings.get("APP_ENV") or "",
            "",
        )
        return TelemetryUsageReporter(core)
    except Exception as error:
        logger.error(
            "Could not build the Langfuse reporter of the telemetry library; nothing is reported to Langfuse",
            error_type=type(error).__name__,
        )
        return None
