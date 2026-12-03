from typing import Optional

from session_runtime.application.ports.outbound.activity_port import ActivityPort
from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.application.ports.outbound.ids_port import IdsPort
from session_runtime.application.ports.outbound.model_port import ModelPort
from session_runtime.application.ports.outbound.prices_port import PricesPort
from session_runtime.application.ports.outbound.trace_port import TracePort
from session_runtime.application.ports.outbound.usage_port import UsagePort
from session_runtime.application.runtime.metrics.helpers.log_llm_call import log_llm_call
from session_runtime.application.runtime.session.message_service import MessageService
from session_runtime.application.runtime.session.session_registry import SessionRegistry
from session_runtime.application.runtime.session.session_service import SessionService
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.application.selector.configuration_selector import ConfigurationSelector
from session_runtime.domain.operations.inputs.inputs_reader import InputsReader


def new_session_service(
    selector: ConfigurationSelector,
    model: ModelPort,
    settings: RuntimeSettings,
    prices: PricesPort,
    ids: IdsPort,
    usage: UsagePort,
    trace: Optional[TracePort] = None,
    clock: Optional[ClockPort] = None,
    registry: Optional[SessionRegistry] = None,
    activity: Optional[ActivityPort] = None,
) -> SessionService:
    """What the HTTP layer calls: the sessions in memory and the messages, which read the current configuration snapshot (through the selector) once each and keep it to the end of
    their run."""
    if registry is None:
        registry = SessionRegistry()
    messages = MessageService(
        registry,
        selector,
        InputsReader(),
        settings,
        ids,
        prices,
        log_llm_call,
        usage,
        trace,
        clock,
        activity,
    )
    return SessionService(model, registry, messages, ids, activity)
