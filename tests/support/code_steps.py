"""What the tests of the code steps build: the context of a code step over fakes, plans of actions, and answers of a model for one action."""
import json

from session_runtime.domain.base_objects.default_response.response import Response
from engine.application.services.clock.current_date_text import CurrentDateText
from session_runtime.domain.operations.models.model_chooser import ModelChooser
from session_runtime.application.runtime.llm.request_builder import RequestBuilder
from session_runtime.application.runtime.llm.schemas.answer_schema import AnswerSchema
from session_runtime.application.runtime.llm.schemas.schema_loader import SchemaLoader
from session_runtime.application.runtime.llm.step_caller import StepCaller
from session_runtime.application.runtime.llm.system_prompt_builder import SystemPromptBuilder
from engine.application.services.settings.agent_settings import AgentSettings
from session_runtime.application.runtime.steps.code.code_step_context import CodeStepContext
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from session_runtime.application.runtime.tools.tool_servers import ToolServers
from session_runtime.domain.base_objects.default_response.action.action import Action
from engine.domain.base_objects.model_set.model_set import ModelSet
from engine.domain.base_objects.profile.profile import Profile
from tests.support.fakes import FakeRandom, FakeSettings, RepositoryResources, ScriptedLLM
from tests.support.llm import Chain
from tests.support.steps import ROOT, USAGE, step
from tests.support.flat_resources import RESOURCES_VIEW

STEPS = {name: step(name) for name in ("cognitive_worker", "mcp_operator", "data_engineer")}
SERVER = "dynamics_microservice"


def action(id="a1", description="do it", action_type=None, tool=None, parameters=None, dependencies=None, subactions=None, server=SERVER):
    """An action of a plan. A tool call has its tool and its arguments."""
    built = Action.of(
        id,
        description,
        action_type or ("mcp_tool_call" if tool else "analysis"),
        server if tool else None,
        tool,
        parameters if tool else None,
        dependencies,
    )
    if subactions:
        built.subactions = {sub.id.value: sub for sub in subactions}
    return built


def tool_action(id="a1", tool="customer_orders", parameters=None, **action_options):
    return action(id, tool=tool, parameters=parameters or {"customer": "C1"}, **action_options)


def answer_for(output=None, error=None, id="a1"):
    """What a model answers for one action: the actions schema with its output or its error."""
    action_answer = {"id": id, "description": "x", "action_type": "analysis"}
    if output is not None:
        action_answer["output"] = output
    if error is not None:
        action_answer["error"] = error
    return Response.from_model_json({"actions": [action_answer]}, USAGE)


def nothing_answer():
    return Response.from_model_json({"actions": []}, USAGE)


class Parts:
    """A context of a code step with every fake kept for the test to read."""

    settings: FakeSettings
    llm: ScriptedLLM
    chain: Chain
    caller: StepCaller
    tools: object
    activity: ContextToolActivity
    servers: ToolServers
    random: FakeRandom
    context: CodeStepContext

    def __init__(self, llm=None, tools=None, settings=None, steps=None, max_mcp_calls=None, server_names=(SERVER,), llm_with_activity=None):
        self.settings = settings or FakeSettings({"AI_AGENT_RETRY_WAIT_SECONDS": "0"})
        self.llm = llm if llm is not None else ScriptedLLM()
        self.chain = Chain(self.llm, self.settings)
        resources = RepositoryResources()
        sets = {"proven": ModelSet.from_file(
            "proven",
            json.loads((RESOURCES_VIEW / "model_sets" / "proven.json").read_text(encoding="utf-8")),
        )}
        chooser = ModelChooser(
            Profile.from_dict({"flow": "special", "models": "proven"}, "default"),
            sets,
        )
        loader = SchemaLoader(resources)
        self.caller = StepCaller(
            chooser,
            RequestBuilder(SystemPromptBuilder(
                resources,
                CurrentDateText(self.chain.clock),
            )),
            self.chain.caller,
            AnswerSchema(loader),
            "special",
            server_names=server_names,
        )
        self.tools = tools
        self.activity = ContextToolActivity()
        self.servers = ToolServers(server_names, tools)
        self.random = FakeRandom(1)
        self.context = CodeStepContext(
            self.caller,
            self.servers,
            tools,
            self.activity,
            self.chain.metrics,
            AgentSettings(self.settings),
            ModelInputText(),
            steps or STEPS,
            max_mcp_calls,
            self.random,
        )

    @property
    def metrics(self):
        return self.chain.metrics
