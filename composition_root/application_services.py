from engine.application.assembly.agent_assembler import AgentAssembler
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.application.services.files.config_loader import ConfigLoader
from engine.application.services.files.file_existence_check import FileExistenceCheck
from engine.application.services.files.prompt_reader import PromptReader
from session_runtime.application.selector.flow_builder import FlowBuilder
from session_runtime.application.runtime.metrics.helpers.log_llm_call import log_llm_call
from engine.application.services.files.price_list_loader import PriceListLoader
from engine.application.services.usage.usage_report import UsageReport
from session_runtime.application.runtime.profile.profile_runner import ProfileRunner
from session_runtime.application.selector.state_inputs import StateInputs
from session_runtime.domain.operations.inputs.inputs_reader import InputsReader
from session_runtime.application.runtime.session.message_service import MessageService
from session_runtime.application.selector.profile_gate import ProfileGate
from session_runtime.application.runtime.session.session_registry import SessionRegistry
from session_runtime.application.runtime.session.session_service import SessionService
from engine.application.services.settings.agent_settings import AgentSettings
from engine.application.services.tools.context_tool_activity import ContextToolActivity
from composition_root.mcp_adapters import McpAdapters
from composition_root.outbound_adapters import OutboundAdapters


# Used by: `create_app()`, `CheckAgent`, `load_tables()`, `ProfileRuns`, `main()`; the tests also use it.
# Path: composition_root/create_app.py, scripts/check_agent.py, scripts/model_tables.py, scripts/run_profile.py
# Used for: The application, wired: the assembly of the configuration, and the `SessionService` that serves it.
class ApplicationServices:
    """The application, wired: the assembly of the configuration, and the `SessionService` that serves it. Nothing here is a singleton: one `ContextToolActivity` is made
    and given both to the MCP adapter (which reports into it) and to the flows (which read it)."""

    @staticmethod
    def assemble(outbound: OutboundAdapters) -> AssemblyResult:
        source = outbound.config_source
        return AgentAssembler(
            ConfigLoader(source),
            PromptReader(source),
            FileExistenceCheck(outbound.resources),
        ).assemble()

    @staticmethod
    def profile_runner(outbound: OutboundAdapters, assembly: AssemblyResult, activity: ContextToolActivity, mcp: McpAdapters) -> ProfileRunner:
        """Runs ONE profile for one message, with no session and no token check: what `scripts/run_profile.py` uses (the service puts the gates in front of it)."""
        settings, configuration = outbound.settings, assembly.configuration
        builder = FlowBuilder(
            configuration,
            outbound.llm,
            mcp.tools,
            mcp.server_names,
            outbound.resources,
            outbound.clock,
            activity,
            AgentSettings(settings),
            outbound.random,
            assembly.prompt_overrides,
        )
        return ProfileRunner(
            configuration,
            builder,
            StateInputs(AgentSettings(settings)),
        )

    @staticmethod
    def session_service(outbound: OutboundAdapters, assembly: AssemblyResult, activity: ContextToolActivity, mcp: McpAdapters) -> SessionService:
        settings, configuration = outbound.settings, assembly.configuration
        registry = SessionRegistry()

        def hash_of_profile(name: str) -> str:
            return assembly.hashes.hash_of(name) or "0" * 64

        runner = ApplicationServices.profile_runner(outbound, assembly, activity, mcp)
        messages = MessageService(
            configuration,
            registry,
            ProfileGate(configuration),
            InputsReader(),
            runner,
            AgentSettings(settings),
            outbound.ids,
            PriceListLoader(outbound.resources).load(),
            log_llm_call,
            UsageReport(outbound.usage_reporter),
            hash_of_profile,
        )
        return SessionService(outbound.llm, registry, messages, outbound.ids)
