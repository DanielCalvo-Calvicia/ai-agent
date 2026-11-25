"""What the tests of `service` build: the whole application over fakes with the REAL assembled configuration, plus a profile that needs a token."""
import dataclasses
import hashlib

from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.start_session.start_session_request_dto import StartSessionRequestDTO
from composition_root.containers.session_runtime.engine_link_container import configuration_link
from composition_root.dependencies.engine.catalog_dependencies import new_catalog
from engine.application.catalog.configuration_service import ConfigurationService
from engine.domain.base_objects.agent_configuration.value_objects.configuration_snapshot import ConfigurationSnapshot
from session_runtime.application.selector.configuration_selector import ConfigurationSelector
from session_runtime.application.runtime.metrics.helpers.log_llm_call import log_llm_call
from engine.application.services.usage.usage_report import UsageReport
from session_runtime.domain.operations.inputs.inputs_reader import InputsReader
from session_runtime.application.runtime.session.message_service import MessageService
from session_runtime.application.runtime.flow.helpers.resolve_waiting_question import resolve_waiting_question
from session_runtime.application.runtime.session.session_registry import SessionRegistry
from session_runtime.application.runtime.session.session_service import SessionService
from engine.application.services.settings.agent_settings import AgentSettings
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from engine.domain.base_objects.profile.profile import Profile
from tests.application.fakes import FakeClock, FakeIds, FakeRandom, FakeSettings, RecordingUsageReporter, RepositoryResources, ScriptedLLM
from tests.application.engine.profile.helpers import ASSEMBLED
from tests.application.fakes.fixed_prices import FixedPrices
from tests.application.fakes.model_over import model_over

TOKEN = "the-secret-token-123"
TOKEN_HASH = hashlib.sha256(TOKEN.encode("utf-8")).hexdigest()
PROTECTED = Profile.from_dict(
    {"flow": "special", "models": "proven", "token_sha256": TOKEN_HASH},
    "protected",
)


def _with_known_token(profile):
    """The same profile with a token the tests know (the real ones are the SHA-256 of tokens nobody wrote down)."""
    if profile.name.is_default:
        return profile
    return Profile.from_dict(
        {**profile.to_dict(), "token_sha256": TOKEN_HASH},
        profile.name.value,
    )


def _profiles_with_known_tokens():
    profiles = {}
    for name, known_profile in ASSEMBLED.configuration.profiles.items():
        profiles[name] = _with_known_token(known_profile)
    profiles["protected"] = PROTECTED
    return profiles


CONFIG = dataclasses.replace(
    ASSEMBLED.configuration,
    profiles=_profiles_with_known_tokens(),
)


class Stack:
    """The service with every fake kept for the test to read."""

    llm: ScriptedLLM
    settings: FakeSettings
    ids: FakeIds
    reporter: RecordingUsageReporter
    registry: SessionRegistry
    messages: MessageService
    service: SessionService
    assembly: object
    catalog: object
    selector: object

    def __init__(self, *script, tools=None, settings=None, available=True):
        self.llm = ScriptedLLM(*script, available=available)
        self.settings = settings or FakeSettings({"AI_AGENT_RETRY_WAIT_SECONDS": "0"})
        self.ids = FakeIds()
        self.reporter = RecordingUsageReporter()
        self.registry = SessionRegistry()
        self.assembly = dataclasses.replace(
            ASSEMBLED,
            configuration=CONFIG,
        )
        self.catalog = new_catalog(
            self.assembly,
            "files-1",
        )
        self.selector = ConfigurationSelector(
            configuration_link(ConfigurationService(self.catalog, None)),
            model_over(self.llm),
            tools,
            ASSEMBLED.server_names,
            RepositoryResources(),
            FakeClock(),
            ContextToolActivity(),
            AgentSettings(self.settings),
            FakeRandom(1),
        )
        self.messages = MessageService(
            self.registry,
            self.selector,
            InputsReader(),
            AgentSettings(self.settings),
            self.ids,
            FixedPrices(PriceList()),
            log_llm_call,
            UsageReport(self.reporter),
        )
        self.service = SessionService(
            model_over(self.llm),
            self.registry,
            self.messages,
            self.ids,
        )

    def swap_configuration(self, configuration):
        """A reload of the engine: the next snapshot (the version after the current one) holds that configuration. A message that starts after it is served by it."""
        current = self.catalog.current()
        return self.catalog.swap(
            ConfigurationSnapshot(
                current.version + 1,
                dataclasses.replace(current.assembly, configuration=configuration),
                f"files-{current.version + 1}",
            ),
        )

    def start(self, username="ann", email=None, name=None):
        return self.service.start_session(StartSessionRequestDTO(
            user_id="user-1",
            username=username,
            email=email,
            session_name=name,
        ))

    def send(self, message="hello", session_id="session-1", **fields):
        if fields.get("profile") not in (None, "default") and "token" not in fields:
            fields["token"] = TOKEN                     # a client that knows the token of the profile it asks
        return self.service.message_received(MessageReceivedRequestDTO(
            user_id="user-1",
            session_id=session_id,
            message=message,
            **fields,
        ))

    def session(self, session_id="session-1"):
        return self.registry.get(session_id)
