from dataclasses import dataclass
from typing import Optional

from composition_root.paths import ProjectPaths
from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.application.ports.outbound.ids_port import IdsPort
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.random_port import RandomPort
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.application.ports.outbound.usage_reporter_port import UsageReporterPort
from engine.infrastructure.outbound.clock.system_clock import SystemClock
from engine.infrastructure.outbound.config.environment_settings import EnvironmentSettings
from engine.infrastructure.outbound.config.file_config_source import FileConfigSource
from engine.infrastructure.outbound.config.file_resources import FileResources
from engine.infrastructure.outbound.ids.uuid_ids import UuidIds
from engine.infrastructure.outbound.llm.shared.providers.config import LLMConfig
from engine.infrastructure.outbound.llm.vercel.adapter import VercelAIAdapter
from engine.infrastructure.outbound.random.system_random import SystemRandom
from engine.infrastructure.outbound.usage.langfuse import LangfuseUsageReporter


# Used by: `ApplicationServices`, `create_app()`, `CheckAgent`, `load_tables()`, `ProfileRuns`, `main()`; the tests also use it.
# Path: composition_root/application_services.py, composition_root/create_app.py, scripts/check_agent.py, scripts/model_tables.py, scripts/run_profile.py
# Used for: One adapter for every outbound port that does not depend on what was assembled (the MCP tools do: `McpAdapters`).
@dataclass(frozen=True)
class OutboundAdapters:
    """One adapter for every outbound port that does not depend on what was assembled (the MCP tools do: `McpAdapters`). `real` builds the ones the service runs with;
    a test builds this with a fake for each."""
    settings: SettingsPort
    resources: ResourcePort
    config_source: ConfigSourcePort
    clock: ClockPort
    ids: IdsPort
    random: RandomPort
    llm: LLMOutboundPort
    usage_reporter: Optional[UsageReporterPort] = None       # None unless the LANGFUSE_* keys are set

    @classmethod
    def real(cls, root: str) -> "OutboundAdapters":
        settings = EnvironmentSettings()
        resources_root = ProjectPaths(root).resources_root
        return cls(
            settings=settings,
            resources=FileResources(resources_root),
            config_source=FileConfigSource(resources_root, settings),
            clock=SystemClock(),
            ids=UuidIds(),
            random=SystemRandom(),
            llm=VercelAIAdapter(LLMConfig.from_settings(settings)),
            usage_reporter=LangfuseUsageReporter.from_settings(settings),
        )
