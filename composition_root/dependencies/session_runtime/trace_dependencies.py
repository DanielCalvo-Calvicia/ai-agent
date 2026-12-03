import re
from typing import Mapping, Sequence, Tuple

from engine.application.services.settings.agent_settings import AgentSettings
from session_runtime.application.ports.inbound.trace_reader_port import TraceReaderPort
from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.application.ports.outbound.trace_port import TracePort
from session_runtime.application.ports.outbound.trace_store_port import TraceStorePort
from session_runtime.application.runtime.trace.redacting_trace import RedactingTrace
from session_runtime.application.runtime.trace.trace_reader_service import TraceReaderService
from session_runtime.infrastructure.outbound.trace.memory_trace_store import MemoryTraceStore

SECRET_VARIABLE = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|AUTH|DSN|_URL)$")
SHORTEST_SECRET_VALUE = 4


def secret_values_of(environment: Mapping[str, str], admin_token: str) -> Tuple[str, ...]:
    """The values that must never be kept in a trace: the admin token and the value of every variable named like a key, a token, a secret, a password, an authorization, a DSN or an
    address (the URL of an MCP server). A value shorter than four characters is not a secret. Names are never kept, only values."""
    values = []
    if len(admin_token) >= SHORTEST_SECRET_VALUE:
        values.append(admin_token)
    for name, variable_value in environment.items():
        if SECRET_VARIABLE.search(name.upper()) and len(variable_value) >= SHORTEST_SECRET_VALUE:
            values.append(variable_value)
    return tuple(sorted(set(values)))


def new_trace_store(clock: ClockPort, settings: AgentSettings) -> MemoryTraceStore:
    """The in-memory trace store with the bounds of the settings (`AI_AGENT_TRACE_MAX_MESSAGES`, `AI_AGENT_TRACE_MAX_BYTES`)."""
    return MemoryTraceStore(
        clock,
        settings.trace_max_messages(),
        settings.trace_max_bytes(),
    )


def new_redacting_trace(store: TracePort, secret_values: Sequence[str]) -> RedactingTrace:
    return RedactingTrace(store, secret_values)


def new_trace_reader(store: TraceStorePort) -> TraceReaderPort:
    return TraceReaderService(store)
