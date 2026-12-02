from typing import Any, Mapping

from session_runtime.application.ports.inbound.dashboard_reader_port import DashboardReaderPort
from session_runtime.application.ports.outbound.activity_store_port import ActivityStorePort
from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.application.ports.outbound.configuration_overview_port import ConfigurationOverviewPort
from session_runtime.application.ports.outbound.configuration_port import ConfigurationPort
from session_runtime.application.ports.outbound.open_sessions_port import OpenSessionsPort
from session_runtime.application.ports.outbound.prices_port import PricesPort
from session_runtime.application.ports.outbound.resource_port import ResourcePort
from session_runtime.application.runtime.dashboard.dashboard_service import DashboardService
from session_runtime.application.runtime.session.registry_sessions import RegistrySessions
from session_runtime.application.runtime.session.session_registry import SessionRegistry
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.infrastructure.outbound.dashboard.memory_activity import MemoryActivity


def new_activity(clock: ClockPort) -> MemoryActivity:
    """What the service has been doing, counted in memory, for the dashboard."""
    return MemoryActivity(clock)


def new_open_sessions(registry: SessionRegistry) -> OpenSessionsPort:
    """The sessions that are open, as the dashboard may see them (no email, no history)."""
    return RegistrySessions(registry)


def new_dashboard_reader(
    configuration: ConfigurationPort,
    overview: ConfigurationOverviewPort,
    sessions: OpenSessionsPort,
    activity: ActivityStorePort,
    resources: ResourcePort,
    clock: ClockPort,
    prices: PricesPort,
    settings: RuntimeSettings,
    internal: Mapping[str, Any],
) -> DashboardReaderPort:
    """The service that reads everything the dashboard shows."""
    return DashboardService(
        configuration,
        overview,
        sessions,
        activity,
        resources,
        clock,
        prices,
        settings,
        internal,
    )
