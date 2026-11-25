from typing import Optional

from engine.application.ports.outbound.ids_port import IdsPort
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.application.ports.outbound.usage_reporter_port import UsageReporterPort
from engine.application.services.files.price_list_loader import PriceListLoader
from engine.application.services.settings.agent_settings import AgentSettings
from engine.application.services.usage.usage_report import UsageReport
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from session_runtime.application.runtime.metrics.helpers.log_llm_call import log_llm_call
from session_runtime.application.runtime.profile.profile_runner import ProfileRunner
from session_runtime.application.runtime.session.message_service import MessageService
from session_runtime.application.runtime.session.session_registry import SessionRegistry
from session_runtime.application.runtime.session.session_service import SessionService
from session_runtime.application.selector.profile_gate import ProfileGate
from session_runtime.domain.operations.inputs.inputs_reader import InputsReader


def new_session_service(
    assembly: AssemblyResult,
    runner: ProfileRunner,
    llm: LLMOutboundPort,
    settings: SettingsPort,
    resources: ResourcePort,
    ids: IdsPort,
    usage_reporter: Optional[UsageReporterPort],
) -> SessionService:
    """What the HTTP layer calls: the sessions in memory, the gates in front of the profile runner (profile, token, inputs) and the metrics of each message."""
    configuration = assembly.configuration
    registry = SessionRegistry()

    def hash_of_profile(name: str) -> str:
        return assembly.hashes.hash_of(name) or "0" * 64

    messages = MessageService(
        configuration,
        registry,
        ProfileGate(configuration),
        InputsReader(),
        runner,
        AgentSettings(settings),
        ids,
        PriceListLoader(resources).load(),
        log_llm_call,
        UsageReport(usage_reporter),
        hash_of_profile,
    )
    return SessionService(llm, registry, messages, ids)
