"""T-12.14: the five doors of the engine, each one called through its adapter with scripted fakes: no runtime is needed."""
import pytest

from engine.application.dtos.inbound.model_call.model_call_request_dto import ModelCallRequestDTO
from engine.application.dtos.inbound.model_call.model_call_tool_dto import ModelCallToolDTO
from engine.application.dtos.inbound.tools.tool_call_request_dto import ToolCallRequestDTO
from engine.application.dtos.inbound.tools.tool_limit_dto import ToolLimitDTO
from engine.application.dtos.outbound.llm import GenericResponse, ResponseMetadata, TokensUsage
from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition, ToolOutcome
from engine.application.dtos.outbound.usage import CallDetails, RequestRecord, ToolCallRecord
from engine.application.services.model.model_call_failed import ModelCallFailed
from engine.application.services.model.model_call_service import ModelCallService
from engine.application.services.platform.platform_service import PlatformService
from engine.application.services.tools.tools_service import ToolsService
from engine.application.services.usage.usage_report import UsageReport
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.operations.failure.failure_kind import FailureKind
from engine.infrastructure.inbound.session_runtime_link.routes.configuration_adapter import ConfigurationAdapter
from engine.infrastructure.inbound.session_runtime_link.routes.model_call_adapter import ModelCallAdapter
from engine.infrastructure.inbound.session_runtime_link.routes.platform_adapter import PlatformAdapter
from engine.infrastructure.inbound.session_runtime_link.routes.tools_adapter import ToolsAdapter
from engine.infrastructure.inbound.session_runtime_link.routes.usage_adapter import UsageAdapter
from tests.support.llm import FAST
from tests.support.fakes import FakeClock, FakeIds, FakeMcpTools, FakeRandom, FakeResources, FakeSettings, RecordingUsageReporter, ScriptedLLM
from tests.engine.application.catalog.helpers import copy_of_resources


# ---- configuration -----------------------------------------------------------------------------------------------------------------------

def test_the_configuration_door_describes_the_current_configuration(tmp_path):
    copy = copy_of_resources(tmp_path)
    description = ConfigurationAdapter(copy.service).describe()
    assert description.version == 1 and "default" in description.profiles and "chat" in description.profiles
    assert description.fingerprint == copy.service.current().fingerprint and description.disabled_profiles == ()


def test_the_configuration_door_reloads_and_says_what_changed(tmp_path):
    copy = copy_of_resources(tmp_path)
    door = ConfigurationAdapter(copy.service)
    copy.edit_profile("chat", models="claude_sonnet")
    reload_result = door.reload()
    assert reload_result.status == "swapped" and reload_result.version == 2 and reload_result.profiles_changed == ("chat",)
    assert door.describe().version == 2


def test_the_configuration_door_says_why_a_reload_was_refused(tmp_path):
    copy = copy_of_resources(tmp_path)
    door = ConfigurationAdapter(copy.service)
    copy.write_profile_text("default", "{ broken")
    reload_result = door.reload()
    assert reload_result.status == "refused" and reload_result.version == 1 and "default" in reload_result.reason


# ---- model call --------------------------------------------------------------------------------------------------------------------------

def _answer(**fields):
    return GenericResponse(
        tokens_usage=TokensUsage(3, 2, 5),
        metadata=ResponseMetadata(
            model=FAST,
            provider="GOOGLE",
            duration_ms=7,
            finish_reason="stop",
        ),
        **fields,
    )


def test_the_model_door_makes_one_call_to_the_model_it_names_and_gives_plain_data_back():
    llm = ScriptedLLM(_answer(text="hello"))
    door = ModelCallAdapter(ModelCallService(llm))
    response = door.call(
        ModelCallRequestDTO(
            model_id=FAST,
            message="hi",
            system_prompt="be brief",
        ),
    )
    assert response.text == "hello" and response.raw is None and response.total_tokens == 5 and response.provider == "GOOGLE" and response.finish_reason == "stop"
    sent = llm.requests[0]
    assert sent.model.id == FAST and sent.message.content.value == "hi" and sent.system_prompt.content.value == "be brief" and len(llm.requests) == 1


def test_the_model_door_carries_the_format_and_the_tools_of_the_call():
    llm = ScriptedLLM(_answer(raw={"user_goal": {"summary": "s", "expected_outcome": "o"}}))
    door = ModelCallAdapter(ModelCallService(llm))
    response = door.call(
        ModelCallRequestDTO(
            model_id=FAST,
            message="hi",
            response_format_name="a_format",
            response_format_schema={"type": "object"},
            tools=(ModelCallToolDTO("t", "does t", {"type": "object"}, read_only=True),),
        ),
    )
    assert response.raw == {"user_goal": {"summary": "s", "expected_outcome": "o"}}
    sent = llm.requests[0]
    assert sent.response_format.name.value == "a_format" and sent.tools[0].name.value == "t" and sent.tools[0].read_only.value is True


def test_the_model_door_retries_nothing_and_classifies_the_failure():
    class RateLimited(Exception):
        status_code = 429

    llm = ScriptedLLM(
        RateLimited("slow"),
        _answer(text="would have worked"),
    )
    door = ModelCallAdapter(ModelCallService(llm))
    with pytest.raises(ModelCallFailed) as raised:
        door.call(ModelCallRequestDTO(model_id=FAST, message="hi"))
    assert raised.value.kind == FailureKind.RATE_LIMIT and len(llm.requests) == 1


def test_the_model_door_refuses_a_model_nobody_knows_before_any_call():
    llm = ScriptedLLM(_answer(text="x"))
    with pytest.raises(InvalidValue):
        ModelCallAdapter(ModelCallService(llm)).call(ModelCallRequestDTO(
            model_id="no-such-model",
            message="hi",
        ))
    assert llm.requests == []


def test_the_model_door_only_takes_a_call_as_plain_data():
    with pytest.raises(TypeError):
        ModelCallAdapter(ModelCallService(ScriptedLLM())).call("just text")


# ---- tools -------------------------------------------------------------------------------------------------------------------------------

def test_the_tools_door_lists_the_tools_of_a_server_as_plain_data():
    definition = ToolDefinition.of("customer_card", "the card", {"type": "object"}, read_only=True)
    door = ToolsAdapter(ToolsService(FakeMcpTools({"dynamics": [definition]})))
    tools = door.list_tools("dynamics")
    assert [(
        tool.name,
        tool.description,
        tool.read_only,
    ) for tool in tools] == [(
        "customer_card",
        "the card",
        True,
    )]
    assert door.list_tools("nobody") == []


def test_the_tools_door_calls_a_tool_inside_the_scope_of_the_request():
    fake = FakeMcpTools(answers={"customer_card": ToolAnswer.success("the card text")})
    door = ToolsAdapter(ToolsService(fake))
    answer = door.call_tool(
        ToolCallRequestDTO(
            tool_name="customer_card",
            arguments={"customer": "C1"},
            limits=(ToolLimitDTO(servers=("dynamics",)), ToolLimitDTO(tools=("customer_card",))),
        ),
    )
    assert answer.text == "the card text" and answer.is_error is False
    name, arguments, scope = fake.calls[0]
    assert name == "customer_card" and arguments == {"customer": "C1"} and scope.may_use("dynamics") and not scope.may_use("other") and len(scope.limits) == 2 and scope.allows(
        "dynamics",
        "customer_card",
    ) and not scope.allows(
        "dynamics",
        "x",
    )


def test_a_tool_call_with_no_scope_has_no_limit():
    fake = FakeMcpTools(answers={"t": ToolAnswer.failure("down")})
    answer = ToolsAdapter(ToolsService(fake)).call_tool(ToolCallRequestDTO(tool_name="t"))
    assert answer.is_error is True and fake.calls[0][2].unlimited


def test_the_tools_door_only_takes_a_call_as_plain_data():
    with pytest.raises(TypeError):
        ToolsAdapter(ToolsService(FakeMcpTools())).call_tool("customer_card")


# ---- usage -------------------------------------------------------------------------------------------------------------------------------

def test_the_usage_door_hands_the_records_to_the_reporter():
    reporter = RecordingUsageReporter()
    door = UsageAdapter(UsageReport(reporter))
    record = RequestRecord("req-1", 1, "triage", "m", 1, 1, 2)
    call = ToolCallRecord("customer_card", ToolOutcome.OK, 12)
    details = CallDetails(message="hi")
    door.report_request(record, "trace-1", "session-1", details)
    door.report_tool_call(call, "trace-1", "session-1", details)
    assert reporter.reports == [(record, "trace-1", "session-1", details)]
    assert reporter.tool_reports == [(call, "trace-1", "session-1", details)]


def test_the_usage_door_never_raises_when_the_reporter_fails():
    door = UsageAdapter(UsageReport(RecordingUsageReporter(fail=True)))
    door.report_request(
        RequestRecord("req-1", 1, "triage", "m", 1, 1, 2),
        "t",
        "s",
        CallDetails(),
    )


def test_the_usage_door_does_nothing_without_a_reporter():
    UsageAdapter(UsageReport()).report_request(
        RequestRecord("req-1", 1, "triage", "m", 1, 1, 2),
        "t",
        "s",
        CallDetails(),
    )


# ---- platform ----------------------------------------------------------------------------------------------------------------------------

def test_the_platform_door_gives_the_clock_the_ids_the_settings_and_the_files():
    clock = FakeClock()
    door = PlatformAdapter(
        PlatformService(
            clock,
            FakeIds(),
            FakeRandom(),
            FakeSettings({"A_SETTING": "yes"}),
            FakeResources({"prompts/a.txt": "hello", "config/b.json": {"k": 1}}),
        ),
    )
    assert door.now() == clock.now() and door.monotonic() == clock.monotonic() and door.time_ns() == clock.time_ns()
    assert door.new_session_id() == "session-1" and door.new_pause_id() == "pause-1" and door.new_trace_id() == "trace-1" and door.new_request_id() == "req-1"
    assert door.setting("A_SETTING") == "yes" and door.setting("MISSING") is None
    assert door.read_text("prompts/a.txt") == "hello" and door.read_json("config/b.json") == {"k": 1}
    assert door.random_generator(3).random() == door.random_generator(3).random()


def test_the_platform_door_waits_through_the_clock():
    clock = FakeClock()
    PlatformAdapter(PlatformService(
        clock,
        FakeIds(),
        FakeRandom(),
        FakeSettings(),
        FakeResources(),
    )).sleep(2.5)
    assert clock.sleeps == [2.5]


def test_the_platform_door_says_the_date_text_and_the_settings_the_runtime_reads():
    clock = FakeClock()
    door = PlatformAdapter(
        PlatformService(
            clock,
            FakeIds(),
            FakeRandom(),
            FakeSettings({"AI_AGENT_MAX_ATTEMPTS": "5", "AI_AGENT_EXPRESSION_SEED": "7"}),
            FakeResources(),
        ),
    )
    values = door.platform_values()
    assert door.now_text() == clock.now_text()
    assert (
        values.max_attempts,
        values.gesture_seed,
        values.history_turns,
        values.parallel_actions,
        values.max_mcp_calls,
    ) == (
        5,
        7,
        6,
        1,
        5,
    )
