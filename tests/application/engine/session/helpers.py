"""What the tests of `service` build: the whole application over fakes with the REAL assembled configuration, plus a profile that needs a token."""
import dataclasses
import hashlib

from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.start_session.start_session_request_dto import StartSessionRequestDTO
from session_runtime.application.selector.flow_builder import FlowBuilder
from session_runtime.application.runtime.metrics.helpers.log_llm_call import log_llm_call
from engine.application.services.usage.usage_report import UsageReport
from session_runtime.application.runtime.profile.profile_runner import ProfileRunner
from session_runtime.application.selector.state_inputs import StateInputs
from session_runtime.domain.operations.inputs.inputs_reader import InputsReader
from session_runtime.application.runtime.session.message_service import MessageService
from session_runtime.application.runtime.flow.helpers.resolve_waiting_question import resolve_waiting_question
from session_runtime.application.selector.profile_gate import ProfileGate
from session_runtime.application.runtime.session.session_registry import SessionRegistry
from session_runtime.application.runtime.session.session_service import SessionService
from engine.application.services.settings.agent_settings import AgentSettings
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from engine.domain.base_objects.profile.profile import Profile
from tests.application.fakes import FakeClock, FakeIds, FakeRandom, FakeSettings, RecordingUsageReporter, RepositoryResources, ScriptedLLM
from tests.application.engine.profile.helpers import ASSEMBLED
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


def _hash_or_placeholder(name):
    return ASSEMBLED.hashes.hash_of(name) or "h" * 64


class Stack:
    """The service with every fake kept for the test to read."""

    llm: ScriptedLLM
    settings: FakeSettings
    ids: FakeIds
    reporter: RecordingUsageReporter
    registry: SessionRegistry
    messages: MessageService
    service: SessionService

    def __init__(self, *script, tools=None, settings=None, available=True):
        self.llm = ScriptedLLM(*script, available=available)
        self.settings = settings or FakeSettings({"AI_AGENT_RETRY_WAIT_SECONDS": "0"})
        self.ids = FakeIds()
        self.reporter = RecordingUsageReporter()
        self.registry = SessionRegistry()
        builder = FlowBuilder(
            CONFIG,
            model_over(self.llm),
            tools,
            ASSEMBLED.server_names,
            RepositoryResources(),
            FakeClock(),
            ContextToolActivity(),
            AgentSettings(self.settings),
            FakeRandom(1),
            ASSEMBLED.prompt_overrides,
        )
        runner = ProfileRunner(
            CONFIG,
            builder,
            StateInputs(AgentSettings(self.settings)),
        )
        self.messages = MessageService(
            CONFIG,
            self.registry,
            ProfileGate(CONFIG),
            InputsReader(),
            runner,
            AgentSettings(self.settings),
            self.ids,
            PriceList(),
            log_llm_call,
            UsageReport(self.reporter),
            _hash_or_placeholder,
        )
        self.service = SessionService(
            model_over(self.llm),
            self.registry,
            self.messages,
            self.ids,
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
