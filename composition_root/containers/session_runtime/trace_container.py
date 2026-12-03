from dataclasses import dataclass
from typing import Mapping, Optional

from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.containers.session_runtime.engine_link_container import engine_link
from composition_root.dependencies.session_runtime.trace_dependencies import new_redacting_trace, new_trace_reader, new_trace_store, secret_values_of
from composition_root.startup.internal_switches import InternalSwitches
from engine.application.services.settings.agent_settings import AgentSettings
from session_runtime.application.ports.inbound.trace_reader_port import TraceReaderPort
from session_runtime.application.ports.outbound.trace_port import TracePort


# Used by: `trace_container()`.
# Path: composition_root/containers/session_runtime/trace_container.py
# Used for: What the traces need when they are on: the port the runtime writes the events of a message into (secrets taken out) and the reader the client asks.
@dataclass(frozen=True)
class TraceContainer:
    """What the traces need when they are on: the port the runtime writes the events of a message into (secrets taken out) and the reader the client asks."""
    trace: TracePort
    reader: TraceReaderPort


def trace_container(platform: PlatformContainer, switches: InternalSwitches, admin_token: str, environment: Mapping[str, str]) -> Optional[TraceContainer]:
    """The trace store, the redaction and the reader, built ONLY when the traces switch is on (and the admin token is set); with it off nothing is built: no store, no lock."""
    if not switches.traces:
        return None
    store = new_trace_store(
        engine_link(platform).clock,
        AgentSettings(platform.settings),
    )
    secret_values = secret_values_of(environment, admin_token)
    return TraceContainer(
        trace=new_redacting_trace(store, secret_values),
        reader=new_trace_reader(store),
    )
