"""What the tests of `flow_run` build: the REAL configuration of the repository as domain objects, a flow builder over fakes, and the answers of a model."""
import json
import pathlib
from typing import Optional

from engine.application.dtos.outbound.llm import TokensUsage
from session_runtime.domain.base_objects.default_response.response import Response
from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition
from session_runtime.application.selector.flow_builder import FlowBuilder
from session_runtime.application.runtime.flow.flow_runner import FlowRunner
from session_runtime.application.runtime.metrics.helpers.log_llm_call import log_llm_call
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics
from engine.application.services.usage.usage_report import UsageReport
from engine.application.services.settings.agent_settings import AgentSettings
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from engine.domain.base_objects.model_set.model_set import ModelSet
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.prompt.prompt import Prompt
from engine.domain.base_objects.step.step import Step
from tests.support.fakes import FakeClock, FakeIds, FakeMcpTools, FakeRandom, FakeSettings, RecordingUsageReporter, RepositoryResources, ScriptedLLM
from tests.support.fakes.model_over import model_over
from tests.support.flat_resources import RESOURCES_VIEW

ROOT = pathlib.Path(__file__).resolve().parents[2]
USAGE = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
SERVER = "dynamics_microservice"
CONTRACT = "returned: 1\ncoverage: all\n\norder 1"
READ_TOOL = ToolDefinition.of(
    "customer_orders",
    "The orders of a customer",
    {"type": "object"},
    read_only=True,
)


def _json(*parts):
    return json.loads(RESOURCES_VIEW.joinpath(*parts).read_text(encoding="utf-8"))


def real_config() -> AgentConfiguration:
    """Every flow, step and model set of the repository, and the text of the prompt of each step, as the assembly will hold them."""
    steps = {}
    for path in sorted((RESOURCES_VIEW / "step_defs").glob("*.json")):
        steps[path.stem] = Step.from_dict(
            _json("step_defs", path.name),
            path.stem,
        )
    flows = {}
    for path in sorted((RESOURCES_VIEW / "flows").glob("*.json")):
        flows[path.stem] = Flow.from_dict(
            _json("flows", path.name),
            path.stem,
        )
    sets = {}
    for path in sorted((RESOURCES_VIEW / "model_sets").glob("*.json")):
        sets[path.stem] = ModelSet.from_file(
            path.stem,
            _json("model_sets", path.name),
        )
    prompts = {}
    for name, step in steps.items():
        if step.prompt is None:
            continue
        prompts[name] = Prompt((RESOURCES_VIEW / step.prompt.file).read_text(encoding="utf-8"))
    return AgentConfiguration(flows=flows, steps=steps, model_sets=sets, step_prompts=prompts)


CONFIG = real_config()


def profile(flow="special", **profile_fields):
    return Profile.from_dict({"flow": flow, "models": "proven", **profile_fields}, "default")


def own_steps_profile(steps, **profile_fields):
    return Profile.from_dict({"steps": steps, "models": "proven", **profile_fields}, "default")


TRIAGE_OUTCOME = "the triage outcome"


def triage_goal():
    """The `user_goal` the triage writes: the outcome the user wants, and no reply yet (`agent_response` is empty)."""
    return {"user_goal": {"summary": "s", "expected_outcome": TRIAGE_OUTCOME, "agent_response": ""}}


def goal(agent_response, expected_outcome=TRIAGE_OUTCOME):
    """The `user_goal` a writer or the editor returns: the reply in `agent_response`, the outcome the triage wrote kept as it was."""
    return {"user_goal": {
        "summary": "s",
        "expected_outcome": expected_outcome,
        "agent_response": agent_response,
    }}


def ok(**parts):
    """A model answer with these parts (and tokens)."""
    return Response.from_model_json(parts, USAGE)


def text(answer_text):
    return Response(
        text=answer_text,
        tokens_usage=TokensUsage(3, 2, 5),
    )


TRIAGE = dict(
    intent={"primary": "information_request", "secondary": [], "confidence": 0.9},
    **triage_goal(),
    task_category={"domain": "data", "type": "analysis", "complexity": "low"},
    next_step={"status": "proceed", "ready_to_execute": True},
)
TOOL_PLAN = dict(
    actions=[{
        "id": "a1",
        "description": "orders of C1",
        "action_type": "mcp_tool_call",
        "mcp_context": {
            "server_id": SERVER,
            "tool_name": "customer_orders",
            "parameters": {"customer": "C1"},
        },
    }],
    next_step={"status": "proceed", "ready_to_execute": True},
)
SAFE = dict(
    safety_and_validation={"requires_confirmation": False, "sensitive": False},
    next_step={"status": "proceed", "ready_to_execute": True},
)
CONFIRM = dict(
    safety_and_validation={"requires_confirmation": True, "sensitive": True},
    next_step={
        "status": "awaiting_confirmation",
        "ready_to_execute": False,
        "recommended_action": "Ask the user to confirm reading the orders.",
    },
)
ASK = dict(next_step={
    "status": "awaiting_user_input",
    "ready_to_execute": False,
    "requested_user_input": ["the customer code"],
})
EDITED = dict(
    **goal("The final answer."),
    next_step={"status": "complete"},
)


def verdict(kind, answer="", message=""):
    return Response(
        raw={"verdict": kind, "answer": answer, "message_to_user": message},
        tokens_usage=TokensUsage(3, 2, 5),
    )


class Run:
    """A flow runner for one message over fakes, with every fake kept for the test to read."""

    llm: ScriptedLLM
    settings: FakeSettings
    clock: FakeClock
    reporter: RecordingUsageReporter
    activity: ContextToolActivity
    tools: Optional[FakeMcpTools]
    metrics: MessageMetrics
    builder: FlowBuilder
    runner: FlowRunner

    def __init__(self, profile_, *script, tools=None, server_names=(SERVER,), settings=None, overrides=None, config=None, trace=None):
        self.llm = ScriptedLLM(*script)
        self.settings = settings or FakeSettings({"AI_AGENT_RETRY_WAIT_SECONDS": "0"})
        self.clock = FakeClock()
        self.reporter = RecordingUsageReporter()
        self.activity = ContextToolActivity()
        self.tools = tools
        self.metrics = MessageMetrics(
            FakeIds(),
            PriceList(),
            log_llm_call,
            UsageReport(self.reporter),
        )
        self.metrics.begin_message("t", "s", "the user said", profile="p", flow="f", client="c")
        self.builder = FlowBuilder(
            config or CONFIG,
            model_over(self.llm),
            tools,
            server_names,
            RepositoryResources(),
            self.clock,
            self.activity,
            AgentSettings(self.settings),
            FakeRandom(1),
            overrides,
        )
        self.runner = self.builder.build(profile_, self.metrics, trace)

    def steps_called(self):
        return [record.phase_name for record in self.metrics.request_log]


def orders_tools():
    return FakeMcpTools(
        {SERVER: [READ_TOOL]},
        {"customer_orders": ToolAnswer.success(CONTRACT)},
    )
