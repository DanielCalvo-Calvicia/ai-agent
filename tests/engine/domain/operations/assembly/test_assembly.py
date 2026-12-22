"""T-09.9: the checks that need more than one object (operations/assembly). Ported from `TestNamesAndKeys`, `TestWhatAStepReads`, `TestTheResultOfAFlow`, `TestModels`,
`TestTools` and `TestProductionAndStrictMode` of old/tests/test_assemble.py: the cases that are about a key of a file, a file that cannot be read or a script
are the objects' own rules (T-09.3 to T-09.7) or the application's. Here every check is a function of objects that returns an AssemblyReport (or a list of
messages): nothing is raised until `raise_on_errors`, so one wrong profile does not stop the others."""
import glob
import json
import os

import pytest

from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects.agent_configuration.value_objects.assembly_report import AssemblyReport
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
from engine.domain.base_objects.flow import Flow
from engine.domain.base_objects.mcp.value_objects.tool_limit import ToolLimit
from engine.domain.base_objects.model_set import ModelSet
from engine.domain.base_objects.profile import Profile
from engine.domain.base_objects.step import Step
from engine.domain.operations.assembly.check_data_flow import check_data_flow
from engine.domain.operations.assembly.check_profile_references import check_profile_references
from engine.domain.operations.assembly.check_step_names import check_step_names
from engine.domain.operations.assembly.check_tool_names import check_tool_names
from engine.domain.operations.assembly.raise_on_errors import raise_on_errors
from engine.domain.operations.assembly.runtime_steps import RUNTIME_PROMPT_STEPS
from tests.architecture.domain_guard.layout_rules import PROJECT_ROOT
from tests.support.flat_resources import RESOURCES_VIEW

LITE = "gemini-3.1-flash-lite"
TOKEN = "ab" * 32
FIELDS = {
    "message": {"always": True},
    "history": {"always": True},
    "answers": {"always": True},
    "user_goal": {},
    "actions": {},
    "next_step": {},
    "reply": {},
    "task_category": {},
}
_ids = iter(range(1000, 2000))


def llm(name, reads=("message",), writes=("user_goal",)):
    return Step.from_dict({
        "name": name,
        "kind": "llm",
        "legacy_id": next(_ids),
        "group": "common",
        "prompt": {"file": "prompts/x.txt"},
        "default_models": [LITE],
        "intent": {"primary": "information_request", "secondary": [], "confidence": 0.9},
        "format_name": f"{name}_format",
        "answer": {
            "required": ["user_goal"],
            "pieces": [{
                "name": "user_goal",
                "file": "general/user_goal/user_goal.schema.json",
                "key": "user_goal",
            }],
        },
        "reads": list(reads),
        "writes": list(writes),
    })


def code(name, reads=(), writes=()):
    return Step.from_dict({
        "name": name,
        "kind": "code",
        "legacy_id": next(_ids),
        "group": "fast",
        "function": f"{name}_function",
        "reads": list(reads),
        "writes": list(writes),
    })


def per_action(name):
    return Step.from_dict({
        "name": name,
        "kind": "llm_per_action",
        "legacy_id": next(_ids),
        "group": "special",
        "prompt": {"file": "prompts/x.txt"},
        "default_models": [LITE],
        "intent": {"primary": "information_request", "secondary": [], "confidence": 0.9},
        "format_name": f"{name}_format",
        "for_each": "actions",
        "answer": {"schema_file": "general/actions/actions.schema.json"},
        "reads": ["actions"],
        "writes": ["actions"],
    })


def steps_of(*steps):
    return {step.name.value: step for step in steps}


def flow(name="main", steps=("planner", "writer"), result_from=None, **extra):
    last_step = steps[-1]
    if isinstance(last_step, str):
        last = last_step
    else:
        last = last_step["step"]
    return Flow.from_dict({
        "name": name,
        "steps": list(steps),
        "result_from": result_from or last,
        **extra,
    })


def profile(name="mine", **profile_fields):
    return Profile.from_dict(
        {"name": name, "token_sha256": TOKEN, "flow": "main", **profile_fields},
        name,
    )


def good_world():
    steps = steps_of(
        llm("planner", reads=("message",), writes=("actions",)),
        llm("writer", reads=("message", "actions"), writes=("user_goal",)),
        code("caller"),
    )
    return dict(
        steps=steps,
        flows={"main": flow()},
        model_sets={"cheap": ModelSet.from_dict({"default": [LITE], "writer": [LITE]}, "cheap")},
    )


def problems(report, kind, name):
    return list(report.problems_of(ProblemKey.of(f"{kind}/{name}")))


class TestToolNames:
    SERVERS = {
        "dyn": ["customer_orders", "order_status"],
        "aws": ["send", "order_status"],
        "empty": None,
        "blank": [],
    }

    def test_a_whole_server_and_a_tool_of_it_are_fine(self):
        assert check_tool_names(
            "tools",
            ToolLimit.of({"servers": ["dyn"], "tools": ["dyn.customer_orders", "customer_orders"]}),
            self.SERVERS,
        ) == []

    def test_an_unknown_server(self):
        [message] = check_tool_names(
            "tools",
            ToolLimit.of({"servers": ["ghost"]}),
            self.SERVERS,
        )
        assert message.startswith("tools.servers: unknown MCP server 'ghost'. Servers: dyn, aws")

    def test_a_tool_the_server_does_not_have(self):
        assert check_tool_names(
            "tools",
            ToolLimit.of({"tools": ["dyn.ghost"]}),
            self.SERVERS,
        ) == [
            "tools.tools: 'dyn' has no tool 'ghost'. Tools: customer_orders, order_status"]
        assert check_tool_names(
            "tools",
            ToolLimit.of({"tools": ["ghost.a"]}),
            self.SERVERS,
        ) == ["tools.tools: unknown MCP server 'ghost' in 'ghost.a'"]

    @pytest.mark.parametrize("server", ["empty", "blank"])
    def test_a_server_that_lists_no_tools_cannot_be_checked_by_tool(self, server):
        assert check_tool_names(
            "tools",
            ToolLimit.of({"tools": [f"{server}.a"]}),
            self.SERVERS,
        ) == [
            f"tools.tools: '{server}' lists no allowed tools, so '{server}.a' cannot be checked"]

    def test_a_bare_name_two_servers_share_is_ambiguous_and_an_unknown_one_is_refused(self):
        assert check_tool_names(
            "tools",
            ToolLimit.of({"tools": ["order_status"]}),
            self.SERVERS,
        ) == [
            "tools.tools: 'order_status' is a tool of dyn and aws: write it as server.tool"]
        assert check_tool_names(
            "tools",
            ToolLimit.of({"tools": ["ghost"]}),
            self.SERVERS,
        ) == ["tools.tools: no MCP server has a tool 'ghost'"]

    def test_the_level_is_in_every_message(self):
        assert check_tool_names(
            "overrides.draft_writer.tools",
            ToolLimit.of({"servers": ["x"]}),
            self.SERVERS,
        )[0].startswith("overrides.draft_writer.tools.servers:")

    def test_without_a_snapshot_of_the_tools_or_a_limit_there_is_nothing_to_say(self):
        assert check_tool_names(
            "tools",
            ToolLimit.of({"servers": ["ghost"]}),
            None,
        ) == [] and check_tool_names(
            "tools",
            None,
            self.SERVERS,
        ) == []

    def test_an_empty_limit_allows_no_tool_and_is_fine(self):
        assert check_tool_names(
            "tools",
            ToolLimit.of({"servers": []}),
            self.SERVERS,
        ) == []

    def test_an_empty_list_of_servers_is_not_an_error_even_with_no_servers_at_all(self):
        assert check_tool_names(
            "tools",
            ToolLimit.of({}),
            {},
        ) == []


class TestStepNames:
    def test_a_good_world_has_no_problem(self):
        world = good_world()
        assert not check_step_names(
            world["steps"],
            world["flows"],
            world["model_sets"],
            FIELDS,
        ).has_problems

    def test_an_unknown_step_of_a_flow(self):
        world = good_world()
        report = check_step_names(
            world["steps"],
            {"main": flow(steps=("planner", "ghost"))},
            world["model_sets"],
            FIELDS,
        )
        [message] = problems(report, "flows", "main")
        assert message.startswith("steps[1]: unknown step 'ghost'. Steps: planner, writer, caller")

    def test_a_flow_cannot_list_a_step_that_runs_once_per_action(self):
        steps = {**good_world()["steps"], "worker": per_action("worker")}
        report = check_step_names(
            steps,
            {"main": flow(steps=("planner", "worker"))},
            {},
            FIELDS,
        )
        assert problems(
            report,
            "flows",
            "main",
        ) == ["steps[1]: 'worker' runs once per action: only the action executor runs it, a flow cannot list it"]

    def test_the_tools_of_a_flow_and_of_its_steps_name_servers_that_exist(self):
        world = good_world()
        wrong = flow(
            steps=({"step": "planner", "tools": {"servers": ["ghost"]}}, "writer"),
            tools={"servers": ["other"]},
        )
        report = check_step_names(world["steps"], {"main": wrong}, {}, FIELDS, {"dyn": ["a"]})
        found = problems(report, "flows", "main")
        assert any(problem_text.startswith("steps[0].tools.servers: unknown MCP server 'ghost'") for problem_text in found) and any(problem_text.startswith("tools.servers: unknown MCP server 'other'") for problem_text in found)

    def test_a_model_set_may_only_name_steps_that_exist_and_have_a_model(self):
        world = good_world()
        sets = {"bad": ModelSet.from_dict(
            {"default": [LITE], "ghost": [LITE], "caller": [LITE]},
            "bad",
        )}
        found = problems(
            check_step_names(world["steps"], {}, sets, FIELDS),
            "model_sets",
            "bad",
        )
        assert any(problem_text.startswith("unknown step 'ghost'. Steps: planner, writer, caller") for problem_text in found)
        assert "'caller' has no model: it is plain code, so a model set cannot name it" in found

    def test_the_two_prompts_the_runtime_runs_itself_may_have_models(self):
        sets = {"ok": ModelSet.from_dict(
            {"default": [LITE], "answer_checker": [LITE], "user_clarification": [LITE]},
            "ok",
        )}
        assert RUNTIME_PROMPT_STEPS == ("answer_checker", "user_clarification")
        assert not check_step_names({}, {}, sets, FIELDS).has_problems

    def test_a_step_may_only_read_and_write_fields_of_the_catalog(self):
        steps = steps_of(llm("planner", reads=("message", "ghost?"), writes=("user_goal", "other")))
        found = problems(
            check_step_names(steps, {}, {}, FIELDS),
            "step_defs",
            "planner",
        )
        assert any(problem_text.startswith("reads: 'ghost' is not a field of config/state_fields.json. Fields: message, history") for problem_text in found)
        assert any(problem_text.startswith("writes: 'other' is not a field of config/state_fields.json") for problem_text in found)

    def test_the_tools_of_a_step_name_servers_that_exist(self):
        step = Step.from_dict({
            **json.loads(json.dumps(good_world()["steps"]["caller"].to_dict())),
            "tools": {"servers": ["ghost"]},
        })
        found = problems(
            check_step_names({"caller": step}, {}, {}, FIELDS, {"dyn": ["a"]}),
            "step_defs",
            "caller",
        )
        assert found and found[0].startswith("tools.servers: unknown MCP server 'ghost'")

    def test_every_file_with_a_problem_is_named_and_the_others_are_not(self):
        world = good_world()
        report = check_step_names(
            world["steps"],
            {"main": flow(steps=("ghost",)), "fine": flow("fine")},
            world["model_sets"],
            FIELDS,
        )
        assert [flagged_file.value for flagged_file in report.problems] == ["flows/main"]


class TestWhatAStepReads:
    def run(self, steps, flow_, required=(), initial=()):
        return check_data_flow(
            "main",
            flow_,
            steps,
            required,
            initial,
            [field_name for field_name, field_entry in FIELDS.items() if field_entry.get("always")],
        )

    def test_a_step_that_reads_what_nobody_writes(self):
        steps = steps_of(
            llm("a", reads=("message", "task_category")),
            llm("b"),
        )
        [message] = self.run(
            steps,
            flow(steps=("a", "b")),
        )
        assert message == ("main: 'a' reads 'task_category' but no step before it writes it, no required input gives it and no initial_state gives it")

    def test_what_an_earlier_step_writes_is_enough(self):
        steps = steps_of(
            llm("a", writes=("task_category",)),
            llm("b", reads=("message", "task_category")),
        )
        assert self.run(
            steps,
            flow(steps=("a", "b")),
        ) == []

    def test_the_order_matters(self):
        steps = steps_of(
            llm("a", writes=("task_category",)),
            llm("b", reads=("message", "task_category")),
        )
        assert len(self.run(
            steps,
            flow(steps=("b", "a")),
        )) == 2             # b reads it before a writes it; and the result step `a` writes no user_goal

    def test_a_required_input_gives_the_field_but_an_accepted_one_does_not(self):
        steps = steps_of(llm("b", reads=("message", "task_category")))
        assert self.run(
            steps,
            flow(steps=("b",)),
            required=["task_category"],
        ) == []
        assert len(self.run(
            steps,
            flow(steps=("b",)),
        )) == 1

    def test_an_initial_value_gives_the_field(self):
        assert self.run(
            steps_of(llm("b", reads=("message", "task_category"))),
            flow(steps=("b",)),
            initial=["task_category"],
        ) == []

    def test_an_optional_field_need_not_be_there(self):
        assert self.run(
            steps_of(llm("b", reads=("message", "task_category?"))),
            flow(steps=("b",)),
        ) == []

    def test_the_fields_every_run_has_are_there_from_the_start(self):
        assert self.run(
            steps_of(llm("b", reads=("message", "history", "answers"))),
            flow(steps=("b",)),
        ) == []

    def test_a_flow_that_drops_the_step_that_provided_a_field(self):
        steps = steps_of(
            llm("a", writes=("task_category",)),
            llm("b", reads=("message", "task_category")),
        )
        assert self.run(
            steps,
            flow(steps=("a", "b")),
        ) == [] and len(self.run(
            steps,
            flow(steps=("b",)),
        )) == 1

    def test_the_result_step_must_write_a_user_goal(self):
        steps = steps_of(llm("a", writes=("actions",)))
        assert self.run(
            steps,
            flow(steps=("a",)),
        ) == ["the result step 'a' does not write user_goal: the session keeps the input and the output of a request in it"]

    def test_a_result_step_of_plain_code_is_exempt(self):
        assert self.run(
            steps_of(
                llm("a"),
                code("c", reads=("message",)),
            ),
            flow(steps=("a", "c")),
        ) == []

    def test_the_result_comes_from_the_step_the_flow_says(self):
        steps = steps_of(
            llm("a"),
            llm("b", writes=("actions",)),
        )
        assert self.run(
            steps,
            flow(steps=("a", "b"), result_from="a"),
        ) == []
        assert len(self.run(
            steps,
            flow(steps=("a", "b"), result_from="b"),
        )) == 1

    def test_a_flow_with_a_step_that_is_not_declared_has_nothing_to_say_here(self):
        assert self.run(
            steps_of(llm("a")),
            flow(steps=("a", "ghost")),
        ) == []


class TestProfileReferences:
    def run(self, profiles, world=None, mcp=None):
        world = world or good_world()
        return check_profile_references(
            profiles,
            world["flows"],
            world["steps"],
            world["model_sets"],
            FIELDS,
            mcp,
        )

    def test_a_good_profile_has_no_problem(self):
        assert not self.run({"mine": profile(
            models="cheap",
            overrides={"writer": {"prompt_append": {"text": "Be short."}}},
        )}).has_problems

    def test_an_unknown_flow(self):
        assert problems(
            self.run({"mine": profile(flow="ghost")}),
            "profiles",
            "mine",
        ) == ["unknown flow 'ghost'. Flows: main"]

    def test_a_profile_may_list_its_own_steps_and_they_must_exist(self):
        own = Profile.from_dict(
            {"name": "mine", "token_sha256": TOKEN, "steps": ["planner", "writer"]},
            "mine",
        )
        assert not self.run({"mine": own}).has_problems
        wrong = Profile.from_dict(
            {"name": "mine", "token_sha256": TOKEN, "steps": ["planner", "ghost"]},
            "mine",
        )
        assert problems(
            self.run({"mine": wrong}),
            "profiles",
            "mine",
        )[0].startswith("steps[1]: unknown step 'ghost'")

    def test_an_own_step_cannot_run_once_per_action(self):
        world = good_world()
        world["steps"]["worker"] = per_action("worker")
        wrong = Profile.from_dict(
            {
                "name": "mine",
                "token_sha256": TOKEN,
                "steps": ["planner", "worker"],
                "result_from": "planner",
            },
            "mine",
        )
        assert "steps[1]: 'worker' runs once per action: only the action executor runs it, a flow cannot list it" in problems(
            self.run({"mine": wrong}, world),
            "profiles",
            "mine",
        )

    def test_an_unknown_model_set_at_any_level(self):
        mine_profile = profile(
            models="ghost",
            flows={"main": {"models": "ghost2", "steps": {"writer": {"models": "ghost3"}}}},
            overrides={"writer": {"models": "ghost4"}},
        )
        found = problems(
            self.run({"mine": mine_profile}),
            "profiles",
            "mine",
        )
        for where, name in (
            ("models", "ghost"),
            ("flows.main.models", "ghost2"),
            ("flows.main.steps.writer.models", "ghost3"),
            ("overrides.writer.models", "ghost4"),
        ):
            assert any(problem_text.startswith(f"{where}: unknown model set '{name}'. Model sets: cheap") for problem_text in found), where

    def test_an_unknown_step_in_the_overrides_or_a_step_that_is_plain_code(self):
        found = problems(
            self.run({"mine": profile(overrides={
                "ghost": {"models": [LITE]},
                "caller": {"models": [LITE]},
            })}),
            "profiles",
            "mine",
        )
        assert any(problem_text.startswith("overrides.ghost: unknown step 'ghost'. Steps: planner, writer, caller") for problem_text in found)
        assert "overrides.caller: 'caller' has no model: it is plain code" in found

    def test_the_two_prompts_of_the_runtime_may_have_models_in_a_profile(self):
        mine_profile = profile(overrides={
            "answer_checker": {"models": [LITE]},
            "user_clarification": {"models": [LITE]},
        })
        assert not self.run({"mine": mine_profile}).has_problems

    def test_a_flow_change_names_the_flow_it_runs_or_one_that_exists(self):
        world = good_world()
        world["flows"]["other"] = flow("other")
        assert not self.run(
            {"mine": profile(flows={"main": {"models": [LITE]}, "other": {"models": [LITE]}})},
            world,
        ).has_problems
        assert problems(
            self.run({"mine": profile(flows={"ghost": {"models": [LITE]}})}),
            "profiles",
            "mine",
        )[0].startswith("flows.ghost: unknown flow 'ghost'")

    def test_a_flow_change_may_name_the_own_flow_of_a_profile_with_own_steps(self):
        mine_profile = Profile.from_dict(
            {
                "name": "mine",
                "token_sha256": TOKEN,
                "steps": ["planner", "writer"],
                "flows": {"mine": {"models": [LITE]}},
            },
            "mine",
        )
        assert not self.run({"mine": mine_profile}).has_problems

    def test_an_override_of_a_prompt_needs_a_step_with_a_prompt_that_belongs_to_the_flow(self):
        world = good_world()
        world["steps"]["extra"] = llm("extra")
        found = problems(
            self.run(
                {"mine": profile(overrides={"extra": {"prompt_append": {"text": "x"}}})},
                world,
            ),
            "profiles",
            "mine",
        )
        assert found == ["overrides.extra: 'extra' is not a step of the flow this profile runs"]

    @pytest.mark.parametrize("step", ["caller", "user_clarification", "answer_checker"])
    def test_a_prompt_a_profile_cannot_change(self, step):
        found = problems(
            self.run({"mine": profile(overrides={step: {"prompt_append": {"text": "x"}}})}),
            "profiles",
            "mine",
        )
        assert found == [f"overrides.{step}: the step {step!r} has no prompt a profile can change"]

    def test_an_unknown_step_with_a_prompt_override(self):
        found = problems(
            self.run({"mine": profile(overrides={"ghost": {"prompt_append": {"text": "x"}}})}),
            "profiles",
            "mine",
        )
        assert found[0].startswith("overrides.ghost: unknown step 'ghost'")

    def test_a_per_action_step_may_be_overridden_when_the_flow_has_the_executor(self):
        world = good_world()
        world["steps"]["worker"] = per_action("worker")
        world["steps"]["action_executor"] = code(
            "action_executor",
            reads=("actions",),
            writes=("actions",),
        )
        world["flows"]["main"] = flow(steps=("planner", "action_executor", "writer"))
        mine_profile = profile(overrides={"worker": {"prompt_append": {"text": "x"}}})
        assert not self.run({"mine": mine_profile}, world).has_problems
        world["flows"]["main"] = flow()                                                       # without the executor the flow does not run the worker
        assert problems(
            self.run({"mine": mine_profile}, world),
            "profiles",
            "mine",
        ) == ["overrides.worker: 'worker' is not a step of the flow this profile runs"]

    def test_an_unknown_field_in_inputs_or_initial_state(self):
        mine_profile = profile(
            inputs={"requires": ["ghost"], "accepts": ["other"]},
            initial_state={"third": 1},
        )
        found = problems(
            self.run({"mine": mine_profile}),
            "profiles",
            "mine",
        )
        assert {
            "inputs.requires: 'ghost' is not a field of config/state_fields.json",
            "inputs.accepts: 'other' is not a field of config/state_fields.json",
            "initial_state: 'third' is not a field of config/state_fields.json",
        } <= set(found)

    def test_tools_are_checked_at_every_level(self):
        mine_profile = profile(
            tools={"servers": ["a"]},
            flows={"main": {"tools": {"servers": ["b"]}}},
            overrides={"writer": {"tools": {"servers": ["c"]}}},
        )
        found = problems(
            self.run({"mine": mine_profile}, mcp={"dyn": ["x"]}),
            "profiles",
            "mine",
        )
        for where in (
            "tools.servers",
            "flows.main.tools.servers",
            "overrides.writer.tools.servers",
        ):
            assert any(problem_text.startswith(f"{where}: unknown MCP server") for problem_text in found), where

    def test_without_a_snapshot_of_the_tools_the_names_are_not_checked(self):
        assert not self.run(
            {"mine": profile(tools={"servers": ["ghost"]})},
            mcp=None,
        ).has_problems

    def test_the_data_flow_of_the_flow_it_runs_is_checked_with_its_inputs(self):
        world = good_world()
        world["steps"]["writer"] = llm("writer", reads=("message", "task_category"))
        assert len(problems(
            self.run(
                {"mine": profile()},
                world,
            ),
            "profiles",
            "mine",
        )) == 1
        assert not self.run(
            {"mine": profile(inputs={"requires": ["task_category"]})},
            world,
        ).has_problems
        assert not self.run(
            {"mine": profile(initial_state={"task_category": {}})},
            world,
        ).has_problems

    def test_the_data_flow_of_own_steps_says_steps(self):
        world = good_world()
        world["steps"]["writer"] = llm("writer", reads=("message", "task_category"))
        mine_profile = Profile.from_dict(
            {"name": "mine", "token_sha256": TOKEN, "steps": ["planner", "writer"]},
            "mine",
        )
        assert problems(
            self.run({"mine": mine_profile}, world),
            "profiles",
            "mine",
        )[0].startswith("steps: 'writer' reads 'task_category'")

    def test_one_wrong_profile_does_not_disable_the_others(self):
        report = self.run({"mine": profile(flow="ghost"), "fine": profile("fine")})
        assert list(report.disabled()) == ["mine"] and report.has_problems

    def test_every_problem_of_a_profile_is_kept_not_only_the_first(self):
        mine_profile = profile(flow="ghost", models="ghost", inputs={"requires": ["ghost"]})
        assert len(problems(
            self.run({"mine": mine_profile}),
            "profiles",
            "mine",
        )) >= 3


class TestStrictMode:
    def test_nothing_is_raised_when_there_is_nothing_wrong(self):
        raise_on_errors(AssemblyReport())

    def test_the_first_problem_stops_everything(self):
        report = AssemblyReport().with_problem(
            ProblemKey.of("flows/a"),
            "first",
        ).with_problem(
            ProblemKey.of("profiles/b"),
            "second",
        )
        with pytest.raises(ConfigError, match="^first$"):
            raise_on_errors(report)

    def test_the_reports_of_several_checks_are_merged_in_order(self):
        one = AssemblyReport().with_problem(
            ProblemKey.of("flows/a"),
            "one",
        )
        two = AssemblyReport().with_problem(
            ProblemKey.of("flows/a"),
            "two",
        ).with_problem(
            ProblemKey.of("profiles/p"),
            "three",
        )
        merged = one.merged_with(two)
        assert merged.problems_of(ProblemKey.of("flows/a")) == (
            "one",
            "two",
        ) and merged.all_problems() == [
            "one",
            "two",
            "three",
        ] and list(merged.disabled()) == ["p"]
        assert not one.merged_with(AssemblyReport()).problems_of(ProblemKey.of("profiles/p"))


def _read(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


class TestTheRepositoryAssembles:
    """The real files, checked together: what `scripts/check_agent.py` said was fine (T-05.6) is fine here too."""

    @pytest.fixture(scope="class")
    def real(self):
        def load(kind, cls):
            loaded = {}
            pattern = os.path.join(
                str(RESOURCES_VIEW),
                kind,
                "*.json",
            )
            for file_path in sorted(glob.glob(pattern)):
                file_name = os.path.basename(file_path)[:-5]
                loaded[file_name] = cls.from_dict(
                    _read(file_path),
                    file_name,
                )
            return loaded
        servers = {}
        for path in sorted(glob.glob(os.path.join(
            str(RESOURCES_VIEW),
            "mcps",
            "*.json",
        ))):
            server_dictionary = _read(path)
            servers[server_dictionary.get("name") or os.path.basename(path)[:-5]] = server_dictionary.get("allowed_tools")
        return dict(
            profiles=load("profiles", Profile),
            flows=load("flows", Flow),
            steps=load("step_defs", Step),
            model_sets=load("model_sets", ModelSet),
            fields=_read(os.path.join(
                str(RESOURCES_VIEW),
                "config",
                "state_fields.json",
            ))["fields"],
            servers=servers,
        )

    def test_no_file_has_a_problem(self, real):
        names = check_step_names(
            real["steps"],
            real["flows"],
            real["model_sets"],
            list(real["fields"]),
            real["servers"],
        )
        references = check_profile_references(
            real["profiles"],
            real["flows"],
            real["steps"],
            real["model_sets"],
            real["fields"],
            real["servers"],
        )
        assert names.all_problems() == [] and references.all_problems() == []
        raise_on_errors(names.merged_with(references))

    def test_without_the_snapshot_of_the_tools_there_is_no_problem_either(self, real):
        assert not check_profile_references(
            real["profiles"],
            real["flows"],
            real["steps"],
            real["model_sets"],
            real["fields"],
            None,
        ).has_problems

    def test_a_wrong_edit_of_a_real_file_is_found(self, real):
        broken = dict(real["profiles"])
        broken["chat"] = Profile.from_dict(
            {**real["profiles"]["chat"].to_dict(), "flow": "ghost"},
            "chat",
        )
        report = check_profile_references(
            broken,
            real["flows"],
            real["steps"],
            real["model_sets"],
            real["fields"],
            real["servers"],
        )
        assert list(report.disabled()) == ["chat"]

    def test_the_real_data_flow_of_every_profile(self, real):
        always = [field_name for field_name, field_entry in real["fields"].items() if field_entry.get("always")]
        for name, profile_object in real["profiles"].items():
            if profile_object.has_own_steps:
                flow_ = profile_object.own_flow
            else:
                flow_ = real["flows"][profile_object.flow.value]
            assert check_data_flow(
                name,
                flow_,
                real["steps"],
                profile_object.inputs.required_names,
                profile_object.initial_state,
                always,
            ) == [], name
