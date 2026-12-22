"""T-10.5: the call of one step over the REAL declarations, prompts and schemas of the repository, with a scripted model."""
import json
import pathlib

import pytest

from engine.application.services.clock.current_date_text import CurrentDateText
from session_runtime.domain.operations.models.model_chooser import ModelChooser
from session_runtime.application.runtime.llm.request_builder import RequestBuilder
from session_runtime.application.runtime.llm.schemas.answer_schema import AnswerSchema
from session_runtime.application.runtime.llm.schemas.schema_loader import SchemaLoader
from session_runtime.application.runtime.llm.step_caller import StepCaller
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from engine.domain.base_objects.model_set.model_set import ModelSet
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.step.step import Step
from tests.support.fakes import FakeClock, RepositoryResources, ScriptedLLM
from tests.support.llm import FAST, SLOW, THIRD, Chain, HttpError, answer
from engine.domain.base_objects.llm._shared.value_objects.selected_model import get_selected_model
from tests.support.flat_resources import RESOURCES_VIEW

ROOT = pathlib.Path(__file__).resolve().parents[5]


def _step(name):
    return Step.from_dict(
        json.loads((RESOURCES_VIEW / "step_defs" / f"{name}.json").read_text(encoding="utf-8")),
        name,
    )


def _caller(llm, profile=None, server_names=("dynamics_microservice",), texts=None, overrides=None, flow="special"):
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
    from session_runtime.application.runtime.llm.system_prompt_builder import SystemPromptBuilder
    builder = RequestBuilder(SystemPromptBuilder(
        resources,
        CurrentDateText(FakeClock()),
    ))
    loader = SchemaLoader(resources)
    caller = StepCaller(
        chooser,
        builder,
        chain.caller,
        AnswerSchema(loader),
        flow,
        texts,
        overrides,
        server_names,
    )
    return caller, chain


def test_a_step_is_called_with_the_models_of_the_profile_its_prompt_its_format_and_its_intent():
    caller, chain = _caller(ScriptedLLM(answer("planned")))
    step = _step("project_manager")
    assert caller.call_step(step, "what the user said").text == "planned"
    (request,) = chain.llm.requests
    assert request.model.id == FAST and request.intent == step.intent and request.message.content.value == "what the user said"
    assert request.response_format.name.value == "project_manager_phase2_response_format" and request.response_format.schema.value["required"][0] == "actions"
    assert request.system_prompt.content.value.endswith((RESOURCES_VIEW / "prompts" / "2_project_manager.txt").read_text(encoding="utf-8"))


def test_the_servers_of_the_flow_are_named_in_the_actions_and_the_step_may_name_its_own():
    caller, chain = _caller(ScriptedLLM(
        answer(),
        answer(),
    ))
    step = _step("project_manager")
    caller.call_step(step, "m")
    caller.call_step(step, "m", server_names=["other"])
    first, second = (request.response_format.schema.value for request in chain.llm.requests)

    def server(schema):
        return schema["$defs"]["action"]["properties"]["mcp_context"]["properties"]["server_id"]["enum"]

    assert server(first) == ["", "dynamics_microservice"] and server(second) == ["", "other"]


def test_the_read_only_servers_are_named_for_the_piece_that_asks_for_them():
    caller, chain = _caller(
        ScriptedLLM(answer()),
        server_names=("a", "b"),
    )
    caller.call_step(
        _step("tool_selector"),
        "m",
        read_only_server_names=["b"],
    )
    schema = chain.llm.requests[0].response_format.schema.value
    assert schema["$defs"]["action"]["properties"]["mcp_context"]["properties"]["server_id"]["enum"] == [
        "",
        "b",
    ]


def test_the_models_of_the_step_are_the_list_of_the_profile_the_first_answers_and_the_rest_is_the_fallback():
    caller, chain = _caller(ScriptedLLM(
        HttpError(503),
        HttpError(503),
        HttpError(503),
        answer("fallback answered"),
    ))
    assert caller.call_step(
        _step("triage_specialist"),
        "m",
    ).text == "fallback answered"
    assert [request.model.id for request in chain.llm.requests] == [
        FAST,
        FAST,
        FAST,
        "gemini-3.5-flash-lite",
    ]


def test_a_step_with_no_choice_in_the_profile_uses_its_own_default_model():
    caller, chain = _caller(
        ScriptedLLM(answer()),
        profile=Profile.from_dict({"flow": "special"}, "default"),
    )
    caller.call_step(
        _step("project_manager"),
        "m",
    )
    assert chain.llm.requests[0].model.id == SLOW


def test_the_prompt_text_the_agent_read_and_the_override_of_the_profile_apply():
    caller, chain = _caller(
        ScriptedLLM(answer()),
        texts={"project_manager": "TEXT AT START"},
        overrides={"project_manager": PromptOverride(append="EXTRA RULES")},
    )
    caller.call_step(
        _step("project_manager"),
        "m",
    )
    assert chain.llm.requests[0].system_prompt.content.value.endswith("TEXT AT START\n\nEXTRA RULES")


def test_an_action_is_one_call_with_the_actions_schema_the_tools_the_model_is_told_and_what_runs_them():
    tool = ToolDefinition.of("customer_card", "d", {"type": "object"})
    tools = object()
    caller, chain = _caller(ScriptedLLM(answer("done")))
    step = _step("mcp_operator")
    assert caller.call_action(step, "{'action': 'a'}", [tool], tools, "a1").text == "done"
    (request,) = chain.llm.requests
    assert request.tools == (tool,) and chain.llm.tools_given == [tools] and list(request.response_format.schema.value["properties"]) == ["actions"]
    assert chain.metrics.request_log[0].action_id == "a1" and chain.metrics.request_log[0].phase_name == "mcp_operator"


def test_a_step_that_is_not_run_per_action_cannot_be_called_as_one():
    caller, _ = _caller(ScriptedLLM())
    with pytest.raises(ConfigError, match="not run once per action"):
        caller.call_action(
            _step("project_manager"),
            "m",
        )


def test_a_code_step_calls_no_model():
    caller, chain = _caller(ScriptedLLM())
    for call in (caller.call_step, caller.call_action):
        with pytest.raises(ConfigError, match="calls no model"):
            call(
                _step("action_executor"),
                "m",
            )
    assert chain.llm.requests == []


def test_a_prompt_the_runtime_runs_itself_is_called_with_its_own_format_and_its_prompt_file():
    from engine.domain.base_objects.llm._shared.intent.intent import Intent
    from engine.domain.base_objects.llm.request.response_format.response_format import ResponseFormat
    from engine.domain.base_objects.model_set.value_objects.fallback_list import FallbackList
    caller, chain = _caller(ScriptedLLM(answer("checked")))
    format_ = ResponseFormat.of("answer_checker_phase9_response_format", {"type": "object"})
    step_response = caller.call(
        "answer_checker",
        9,
        "prompts/9_answer_checker.txt",
        FallbackList.of([THIRD]),
        Intent.of("clarification_request", [], 0.9),
        "{}",
        format_,
    )
    request = chain.llm.requests[0]
    assert step_response.text == "checked" and request.model.id == FAST and request.response_format == format_
    assert chain.metrics.request_log[0].phase_name == "answer_checker" and chain.metrics.request_log[0].phase_id == 9


def test_every_declared_step_that_calls_a_model_can_build_its_request_from_the_real_files():
    declared = sorted((RESOURCES_VIEW / "step_defs").glob("*.json"))
    built = 0
    for path in declared:
        step = _step(path.stem)
        if step.kind.value == "code":
            continue
        caller, chain = _caller(ScriptedLLM(answer()))
        if step.kind.value == "llm_per_action":
            call_the_step = caller.call_action
        else:
            call_the_step = caller.call_step
        call_the_step(step, "m")
        assert chain.llm.requests[0].response_format is not None
        built += 1
    assert built == 12
