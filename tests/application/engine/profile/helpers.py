"""What the tests of `profile_run` build: the REAL configuration assembled from the files of the repository (all nine profiles), and a profile runner over fakes."""
import pytest

from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.application.selector.flow_builder import FlowBuilder
from session_runtime.application.runtime.metrics.helpers.log_llm_call import log_llm_call
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics
from engine.application.services.usage.usage_report import UsageReport
from session_runtime.application.runtime.profile.profile_runner import ProfileRunner
from session_runtime.application.selector.state_inputs import StateInputs
from engine.application.services.settings.agent_settings import AgentSettings
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from tests.application.engine.assembly.helpers import assembler
from tests.application.fakes import FakeClock, FakeIds, FakeRandom, FakeSettings, RecordingUsageReporter, RepositoryResources, ScriptedLLM
from tests.application.engine.flow.helpers import EDITED, SAFE, TOOL_PLAN, TRIAGE, goal, ok, orders_tools
from tests.application.fakes.model_over import model_over

ASSEMBLED = assembler().assemble()                     # the nine real profiles, assembled once for every test of this folder


class Harness:
    """A profile runner over fakes with the real configuration; every fake is kept for the test to read."""

    llm: ScriptedLLM
    settings: FakeSettings
    reporter: RecordingUsageReporter
    config: object
    tools: object
    builder: FlowBuilder
    runner: ProfileRunner
    last_metrics: object

    def __init__(self, *script, tools=None, settings=None, config=None):
        self.llm = ScriptedLLM(*script)
        self.settings = settings or FakeSettings({"AI_AGENT_RETRY_WAIT_SECONDS": "0"})
        self.reporter = RecordingUsageReporter()
        self.config = config or ASSEMBLED.configuration
        self.tools = tools
        self.last_metrics = None
        self.builder = FlowBuilder(
            self.config,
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
        self.runner = ProfileRunner(
            self.config,
            self.builder,
            StateInputs(AgentSettings(self.settings)),
        )

    def metrics(self, profile="p"):
        metrics = MessageMetrics(
            FakeIds(),
            PriceList(),
            log_llm_call,
            UsageReport(self.reporter),
        )
        metrics.begin_message(
            "t",
            "s",
            "the user said",
            profile=profile,
            profile_hash=ASSEMBLED.hashes.hash_of(profile),
        )
        return metrics

    def run(self, profile, message="hello", history=None, paused=None, speak_movements=True, inputs=None, metrics=None):
        self.last_metrics = metrics or self.metrics(profile)
        return self.runner.run(
            profile,
            message,
            history,
            paused,
            self.last_metrics,
            speak_movements,
            inputs,
        )

    def steps(self):
        return [record.phase_name for record in self.last_metrics.request_log]


def goal_and_category():
    """The `user_goal` and the `task_category` an earlier profile found, as the values a request carries into a state."""
    response = ok(**TRIAGE)
    return {"user_goal": response.user_goal, "task_category": response.task_category}


def motion(raw):
    return Response.from_model_json(
        raw,
        {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
    )


NO_ACTIONS = dict(actions=[], next_step={"status": "proceed", "ready_to_execute": True})
