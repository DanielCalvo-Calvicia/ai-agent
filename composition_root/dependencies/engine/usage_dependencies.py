from typing import Optional

from engine.application.ports.outbound.settings_port import SettingsPort
from engine.application.ports.outbound.usage_reporter_port import UsageReporterPort
from engine.infrastructure.outbound.usage.langfuse import LangfuseUsageReporter


def new_usage_reporter(settings: SettingsPort) -> Optional[UsageReporterPort]:
    """The Langfuse reporter, or None unless the `LANGFUSE_*` keys are set."""
    return LangfuseUsageReporter.from_settings(settings)
