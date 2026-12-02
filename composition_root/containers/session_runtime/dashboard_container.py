from dataclasses import dataclass
from typing import Optional

from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.containers.session_runtime.engine_link_container import configuration_link, configuration_overview_link, engine_link
from composition_root.dependencies.session_runtime.dashboard_dependencies import new_activity, new_dashboard_reader, new_open_sessions
from composition_root.startup.internal_switches import InternalSwitches
from engine.application.catalog.configuration_service import ConfigurationService
from session_runtime.application.ports.inbound.dashboard_reader_port import DashboardReaderPort
from session_runtime.application.ports.outbound.activity_port import ActivityPort
from session_runtime.application.runtime.session.session_registry import SessionRegistry


# Used by: `dashboard_container()`.
# Path: composition_root/containers/session_runtime/dashboard_container.py
# Used for: What the dashboard needs when it is on: the counters the runtime tells when a session starts or ends and a message finishes, and the reader the
# client asks.
@dataclass(frozen=True)
class DashboardContainer:
    """What the dashboard needs when it is on: the counters the runtime tells when a session starts or ends and a message finishes, and the reader the client asks."""
    activity: ActivityPort
    reader: DashboardReaderPort


def dashboard_container(platform: PlatformContainer, switches: InternalSwitches, configuration: ConfigurationService, registry: SessionRegistry) -> Optional[DashboardContainer]:
    """The activity counters and the dashboard reader, built ONLY when the dashboard switch is on (and the admin token is set); with it off nothing is built. The internal groups it
    shows are names with true or false, never a value."""
    if not switches.dashboard:
        return None
    link = engine_link(platform)
    activity = new_activity(link.clock)
    return DashboardContainer(
        activity=activity,
        reader=new_dashboard_reader(
            configuration_link(configuration),
            configuration_overview_link(configuration),
            new_open_sessions(registry),
            activity,
            link.resources,
            link.clock,
            link.prices,
            link.settings,
            {
                "admin": switches.admin,
                "docs": switches.docs,
                "dashboard": switches.dashboard,
                "traces": switches.traces,
            },
        ),
    )
