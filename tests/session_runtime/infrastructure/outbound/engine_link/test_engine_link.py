"""T-12.15: the runtime gets the time, the ids, the randomness, the project files and the settings through its own ports, answered by the engine's platform door."""
import pytest

from composition_root.containers.session_runtime.engine_link_container import engine_link_of
from engine.application.services.platform.platform_service import PlatformService
from engine.application.services.settings.agent_settings import AgentSettings
from engine.infrastructure.inbound.session_runtime_link.routes.platform_adapter import PlatformAdapter
from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.application.ports.outbound.ids_port import IdsPort
from session_runtime.application.ports.outbound.random_port import RandomPort
from session_runtime.application.ports.outbound.resource_port import ResourcePort
from session_runtime.application.ports.outbound.settings_port import SettingsPort
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from tests.support.fakes import FakeClock, FakeIds, FakeRandom, FakeResources, FakeSettings

VARIABLES = {
    "AI_AGENT_HISTORY_TURNS": ["", "3", "0", "-2", "many"],
    "AI_AGENT_MAX_ATTEMPTS": ["", "5", "0", "x"],
    "AI_AGENT_RETRY_WAIT_SECONDS": ["", "2.5", "-1", "soon"],
    "AI_AGENT_SPEECH_CHARS_PER_SECOND": ["", "20", "0", "fast"],
    "AI_AGENT_EXPRESSION_SEED": ["", "7", "nope"],
    "AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE": ["", "9", "0", "-3", "lots"],
    "AI_AGENT_PARALLEL_ACTIONS": ["", "4", "0", "two"],
}


def _link(settings=None, clock=None, resources=None):
    door = PlatformAdapter(
        PlatformService(
            clock or FakeClock(),
            FakeIds(),
            FakeRandom(),
            settings or FakeSettings(),
            resources or FakeResources(),
        ),
    )
    return engine_link_of(door)


def test_the_runtime_ports_are_answered_by_the_adapters():
    link = _link()
    assert isinstance(
        link.clock,
        ClockPort,
    ) and isinstance(
        link.ids,
        IdsPort,
    ) and isinstance(
        link.random,
        RandomPort,
    ) and isinstance(
        link.resources,
        ResourcePort,
    )
    assert isinstance(link.settings, RuntimeSettings)


def test_the_clock_the_wait_and_the_date_text_come_from_the_engine():
    clock = FakeClock()
    link = _link(clock=clock)
    assert link.clock.now() == clock.now() and link.clock.monotonic() == clock.monotonic() and link.clock.time_ns() == clock.time_ns()
    assert link.clock.now_text() == clock.now_text()
    link.clock.sleep(1.5)
    assert clock.sleeps == [1.5]


def test_the_ids_the_randomness_and_the_files_come_from_the_engine():
    link = _link(resources=FakeResources({"prompts/a.txt": "hello", "config/b.json": {"k": 1}}))
    assert link.ids.new_session_id() == "session-1" and link.ids.new_pause_id() == "pause-1" and link.ids.new_trace_id() == "trace-1" and link.ids.new_request_id() == "req-1"
    assert link.random.generator(5).random() == link.random.generator(5).random()
    assert link.resources.read_text("prompts/a.txt") == "hello" and link.resources.read_json("config/b.json") == {"k": 1}


@pytest.mark.parametrize(
    "variable",
    sorted(VARIABLES),
)
def test_every_setting_gives_the_runtime_what_the_engine_settings_give_it(variable):
    for written_value in VARIABLES[variable]:
        settings = FakeSettings({variable: written_value})
        runtime = _link(settings=settings).settings
        engine = AgentSettings(settings)
        assert runtime.history_limit() == engine.history_limit(), (variable, written_value)
        assert runtime.max_attempts() == engine.max_attempts(), (variable, written_value)
        assert runtime.retry_wait_seconds() == engine.retry_wait_seconds(), (
            variable,
            written_value,
        )
        assert runtime.speech_rate() == engine.speech_rate(), (variable, written_value)
        assert runtime.gesture_seed() == engine.gesture_seed(), (variable, written_value)
        assert runtime.max_mcp_calls() == engine.max_mcp_calls(), (variable, written_value)
        assert runtime.parallel_actions() == engine.parallel_actions(), (variable, written_value)


def test_a_number_a_profile_sets_for_itself_wins_over_the_setting():
    runtime = _link(settings=FakeSettings({
        "AI_AGENT_HISTORY_TURNS": "3",
        "AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE": "9",
    })).settings
    assert runtime.history_limit(1).turns == 1 and runtime.history_limit().turns == 3
    assert runtime.max_mcp_calls(2) == 2 and runtime.max_mcp_calls(0) == 0 and runtime.max_mcp_calls() == 9


def test_a_setting_that_changes_while_the_service_runs_is_seen():
    settings = FakeSettings({"AI_AGENT_MAX_ATTEMPTS": "2"})
    runtime = _link(settings=settings).settings
    assert runtime.max_attempts() == 2
    settings.set("AI_AGENT_MAX_ATTEMPTS", "6")
    assert runtime.max_attempts() == 6


def test_the_settings_port_gives_the_runtimes_own_plain_data():
    link = _link(settings=FakeSettings({"AI_AGENT_PARALLEL_ACTIONS": "3"}))
    port = link.settings._port
    assert isinstance(port, SettingsPort)
    values = port.values()
    assert type(values).__module__.startswith("session_runtime.") and values.parallel_actions == 3
