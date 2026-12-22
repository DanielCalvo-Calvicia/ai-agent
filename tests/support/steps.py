"""What the tests of `steps` build over and over: the real step declarations, a state filled from an answer, and a step caller on a scripted model over the real
files of the repository."""
import json
import pathlib

from engine.application.services.clock.current_date_text import CurrentDateText
from session_runtime.domain.operations.models.model_chooser import ModelChooser
from session_runtime.application.runtime.llm.request_builder import RequestBuilder
from session_runtime.application.runtime.llm.schemas.answer_schema import AnswerSchema
from session_runtime.application.runtime.llm.schemas.schema_loader import SchemaLoader
from session_runtime.application.runtime.llm.step_caller import StepCaller
from session_runtime.application.runtime.llm.system_prompt_builder import SystemPromptBuilder
from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from session_runtime.application.selector.step_builder import StepBuilder
from session_runtime.application.runtime.tools.tool_servers import ToolServers
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.model_set.model_set import ModelSet
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.step.step import Step
from tests.support.fakes import FakeClock, RepositoryResources
from tests.support.llm import Chain
from tests.support.flat_resources import RESOURCES_VIEW

ROOT = pathlib.Path(__file__).resolve().parents[2]
USAGE = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
ANSWER = {
    "intent": {"primary": "information_request", "secondary": [], "confidence": 0.9},
    "user_goal": {
        "summary": "the summary",
        "expected_outcome": "the outcome",
        "agent_response": "",
    },
    "task_category": {"domain": "data", "type": "analysis", "complexity": "low"},
    "actions": [{"id": "a1", "description": "look it up", "action_type": "analysis"}],
    "constraints": {"tone": "neutral", "length": "short", "language": "en", "format": "plain_text"},
    "safety_and_validation": {"requires_confirmation": False, "sensitive": False},
    "next_step": {"ready_to_execute": True, "status": "proceed", "recommended_action": "go"},
}


def step(name):
    return Step.from_dict(
        json.loads((RESOURCES_VIEW / "step_defs" / f"{name}.json").read_text(encoding="utf-8")),
        name,
    )


def response(**parts):
    """A model answer with these parts of ANSWER (all of them when none are named) and tokens."""
    if parts:
        answer_parts = parts
    else:
        answer_parts = {key: ANSWER[key] for key in ANSWER}
    return Response.from_model_json(
        answer_parts,
        USAGE,
    )


def full_state(**changes):
    """A state a flow would have after the triage: the parts of ANSWER loaded."""
    state = FlowState(message="what the user said")
    state.load_from(response())
    for name, new_content in changes.items():
        setattr(state, name, new_content)
    return state


def builder(llm, profile=None, server_names=("dynamics_microservice",)):
    resources = RepositoryResources()
    chain = Chain(llm)
    sets = {name: ModelSet.from_file(
        name,
        json.loads((RESOURCES_VIEW / "model_sets" / f"{name}.json").read_text(encoding="utf-8")),
    ) for name in ("proven",)}
    chooser = ModelChooser(
        profile or Profile.from_dict({"flow": "special", "models": "proven"}, "default"),
        sets,
    )
    request_builder = RequestBuilder(SystemPromptBuilder(
        resources,
        CurrentDateText(FakeClock()),
    ))
    loader = SchemaLoader(resources)
    caller = StepCaller(
        chooser,
        request_builder,
        chain.caller,
        AnswerSchema(loader),
        "special",
        server_names=server_names,
    )
    return StepBuilder(
        caller,
        ModelInputText(),
    ), chain


def servers(tools=None, names=("dynamics_microservice",)):
    return ToolServers(names, tools)


def sent(chain, index=0):
    """What the model was told, as the plain data it reads (JSON) or the text when it is plain text."""
    text = chain.llm.requests[index].message.content.value
    try:
        return json.loads(text)
    except ValueError:
        return text
