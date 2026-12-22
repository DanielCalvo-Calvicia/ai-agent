"""T-09.6: the declaration of a flow (base_objects/flow: Flow, StepRef, the names of the conditions and the hooks). The facts about the real flows are ported from
`TestTheFlowFiles` and `TestTheStepsOfEachFlow` of old/tests/test_flows.py; the six `flows/*.json` are a contract."""
import dataclasses
import glob
import json
import os

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.flow import Flow
from engine.domain.base_objects.flow.flow import KNOWN_KEYS
from engine.domain.base_objects.flow.value_objects.flow_name import FlowName
from engine.domain.base_objects.flow.value_objects.hook_name import HookName
from engine.domain.base_objects.flow.value_objects.pause_condition_name import PauseConditionName
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind
from engine.domain.base_objects.flow.value_objects.step_ref import StepRef
from engine.domain.base_objects.step import Step
from engine.domain.base_objects.step.value_objects.step_kind import StepKind
from tests.architecture.domain_guard.layout_rules import PROJECT_ROOT
from tests.support.flat_resources import RESOURCES_VIEW


class TestNames:
    def test_a_flow_name_is_not_blank_and_is_not_an_enum_a_flow_is_a_file(self):
        assert FlowName("a_new_flow").value == "a_new_flow"
        with pytest.raises(InvalidValue, match="Flow name cannot be empty"):
            FlowName("")

    def test_the_only_condition_is_needs_user_input(self):
        condition_values = []
        for condition in PauseConditionName:
            condition_values.append(condition.value)
        assert condition_values == ["needs_user_input"]
        with pytest.raises(InvalidValue, match="needs_user_input"):
            PauseConditionName.of("invented")

    def test_the_two_hooks(self):
        hook_values = []
        for hook in HookName:
            hook_values.append(hook.value)
        assert hook_values == ["user_clarification", "answer_checker"]
        with pytest.raises(InvalidValue, match="user_clarification, answer_checker"):
            HookName.of("mine")

    def test_a_run_waits_for_information_or_for_a_yes(self):
        assert [kind.value for kind in PauseKind] == ["input", "confirmation"]


class TestStepRef:
    def test_a_text_is_a_step_with_no_rules(self):
        ref = StepRef.from_entry("draft_writer")
        assert ref.step.value == "draft_writer" and ref.pause_if is None and ref.retry_on_status is False and ref.tools is None

    def test_an_object_has_the_step_and_the_rules_of_its_place(self):
        ref = StepRef.from_entry({
            "step": "triage_specialist",
            "pause_if": "needs_user_input",
            "retry_on_status": True,
            "tools": {"servers": ["s"]},
        })
        assert ref.pause_if is PauseConditionName.NEEDS_USER_INPUT and ref.retry_on_status is True and ref.tools.servers == frozenset({"s"})

    def test_it_is_written_as_an_object_with_only_what_it_has(self):
        assert StepRef.from_entry("a").to_entry() == {"step": "a"}
        entry = {"step": "a", "pause_if": "needs_user_input", "retry_on_status": True}
        assert StepRef.from_entry(entry).to_entry() == entry

    @pytest.mark.parametrize(
        "entry, message",
        [
            ({"step": "a", "optional": True}, "'optional'"),
            ({"step": "a", "pause_it": "needs_user_input"}, "'pause_it'"),
            ({"step": "a", "pause_if": "invented"}, "needs_user_input"),
            ({"step": "a", "retry_on_status": "yes"}, "retry_on_status must be true or false"),
            ({"step": "a", "tools": ["s"]}, "tools must be an object"),
            ({}, "Step name cannot be empty"),
            ({"step": ""}, "Step name cannot be empty"),
            (3, "a step of a flow is a name or an object"),
            (None, "a step of a flow is a name or an object"),
        ],
    )
    def test_anything_else_is_refused(self, entry, message):
        with pytest.raises(InvalidValue, match=message):
            StepRef.from_entry(entry)


def _flow(**changes):
    flow_dict = {
        "name": "mine",
        "steps": [{"step": "writer"}, {"step": "editor", "retry_on_status": True}],
        "result_from": "editor",
    }
    flow_dict.update(changes)
    return Flow.from_dict(flow_dict)


class TestFlow:
    def test_it_is_read_from_its_file(self):
        flow = _flow(about="A plain reply.")
        assert flow.name == FlowName("mine") and flow.step_names == (
            "writer",
            "editor",
        ) and flow.result_from.value == "editor" and flow.about == "A plain reply."
        assert flow.on_pause is None and flow.on_resume is None and not flow.can_ask and flow.tools is None and flow.models is None

    def test_a_step_may_be_written_as_a_plain_name(self):
        assert _flow(steps=["writer", "editor"]).step_names == ("writer", "editor")

    def test_a_flow_that_asks_has_both_hooks(self):
        flow = _flow(
            steps=[{"step": "planner", "pause_if": "needs_user_input"}, {"step": "editor"}],
            on_pause="user_clarification",
            on_resume="answer_checker",
        )
        assert flow.can_ask and flow.on_pause is HookName.USER_CLARIFICATION and flow.on_resume is HookName.ANSWER_CHECKER

    def test_a_step_that_can_ask_needs_both_hooks(self):
        for hooks in ({}, {"on_pause": "user_clarification"}, {"on_resume": "answer_checker"}):
            with pytest.raises(InvalidValue, match="needs `on_pause` and `on_resume`"):
                _flow(
                    steps=[{"step": "planner", "pause_if": "needs_user_input"}, {"step": "editor"}],
                    **hooks,
                )

    def test_a_flow_may_limit_its_tools_and_name_its_models(self):
        flow = _flow(tools={"servers": ["dynamics_microservice"]}, models="claude_haiku")
        assert flow.tools.servers == frozenset({"dynamics_microservice"}) and flow.models.set_name.value == "claude_haiku"
        assert _flow(models=["gemini-3.1-flash-lite"]).models.models.ids() == ["gemini-3.1-flash-lite"]

    @pytest.mark.parametrize(
        "changes, message",
        [
            ({"steps": []}, "steps must be a list of steps"),
            ({"steps": "writer"}, "steps must be a list of steps"),
            ({"result_from": "nowhere"}, "result_from 'nowhere' is not a step of the flow"),
            ({"steps": ["writer", "writer"], "result_from": "writer"}, "a step is listed twice"),
            ({"on_pause": "mine"}, "user_clarification, answer_checker"),
            ({"surprise": 1}, "unknown key 'surprise'"),
            ({"about": 3}, "about must be a text"),
            (
                {"models": {"default": ["gemini-3.1-flash-lite"]}},
                "must be a list of model ids or the name of a model set",
            ),
            ({"tools": "dynamics"}, "tools must be an object"),
            ({"tools": {"server": ["s"]}}, "'server'"),
        ],
    )
    def test_a_wrong_flow_is_refused_and_says_what_is_wrong(self, changes, message):
        with pytest.raises(InvalidValue, match=message):
            _flow(**changes)

    def test_a_flow_must_say_which_step_gives_its_result(self):
        with pytest.raises(
            InvalidValue,
            match="no result_from: say which step produces the result of the flow",
        ):
            Flow.from_dict({"name": "mine", "steps": ["writer"]})

    def test_the_name_can_be_given_apart_from_the_file(self):
        assert Flow.from_dict(
            {"steps": ["a"], "result_from": "a"},
            "from-the-file-name",
        ).name.value == "from-the-file-name"

    def test_it_is_written_as_a_file_has_it_and_read_back(self):
        flow = _flow(about="x", tools={"servers": ["s"]}, models="claude_haiku")
        assert Flow.from_dict(flow.to_dict()) == flow
        assert flow.to_dict()["steps"] == [
            {"step": "writer"},
            {"step": "editor", "retry_on_status": True},
        ]

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            _flow().about = "other"

    def test_the_known_keys_are_those_of_the_old_assembly_without_the_unused_optional(self):
        assert set(KNOWN_KEYS) == {
            "schema_version",
            "name",
            "about",
            "steps",
            "on_pause",
            "on_resume",
            "result_from",
            "tools",
            "models",
        }


# ---------------------------------------------------------------------------------------------------------------------
# The real files: a contract
# ---------------------------------------------------------------------------------------------------------------------
def _read(*parts):
    with open(
        os.path.join(
            str(RESOURCES_VIEW),
            *parts,
        ),
        encoding="utf-8",
    ) as handle:
        return json.load(handle)


@pytest.fixture(scope="module")
def flows():
    pattern = os.path.join(
        str(RESOURCES_VIEW),
        "flows",
        "*.json",
    )
    flows_by_name = {}
    for file_path in sorted(glob.glob(pattern)):
        file_name = os.path.basename(file_path)
        flows_by_name[file_name[:-5]] = (
            _read(
                "flows",
                file_name,
            ),
            Flow.from_dict(
                _read(
                    "flows",
                    file_name,
                ),
                file_name[:-5],
            ),
        )
    return flows_by_name


@pytest.fixture(scope="module")
def steps():
    pattern = os.path.join(
        str(RESOURCES_VIEW),
        "step_defs",
        "*.json",
    )
    steps_by_name = {}
    for file_path in sorted(glob.glob(pattern)):
        file_name = os.path.basename(file_path)
        steps_by_name[file_name[:-5]] = Step.from_dict(
            _read(
                "step_defs",
                file_name,
            ),
            file_name[:-5],
        )
    return steps_by_name


class TestTheFlowsOfTheRepository:
    def test_the_flows_are_the_files_of_flows_under_their_public_names(self, flows):
        # ported from old/tests/test_flows.py
        assert list(flows) == [
            "conversation",
            "expression",
            "fast",
            "identification",
            "movement",
            "special",
        ]
        assert all(flow.name.value == name for name, (_, flow) in flows.items())

    def test_each_is_written_as_its_file_has_it(self, flows):
        for name, (raw, flow) in flows.items():
            expected = {}
            for key, entry_value in raw.items():
                if key != "schema_version":
                    expected[key] = entry_value
            assert flow.to_dict() == expected, name

    def test_only_the_flows_that_can_ask_the_user_carry_the_hooks(self, flows):
        # ported from old/tests/test_flows.py
        assert {name for name, (
            _,
            flow,
        ) in flows.items() if flow.can_ask} == {
            "identification",
            "special",
            "movement",
            "fast",
        }
        assert flows["conversation"][1].on_pause is None and flows["expression"][1].on_resume is None

    @pytest.mark.parametrize(
        "name, expected",
        [
            ("identification", ["triage_specialist"]),
            ("conversation", ["draft_writer", "editor_in_chief"]),
            (
                "special",
                [
                    "triage_specialist",
                    "project_manager",
                    "safety_quality_gatekeeper",
                    "action_executor",
                    "draft_writer",
                    "editor_in_chief",
                ],
            ),
            ("movement", ["motion_planner", "motion_validator"]),
            ("expression", ["emotion_reader", "gesture_builder"]),
            ("fast", ["tool_selector", "tool_caller", "answer_writer"]),
        ],
    )
    def test_the_steps(self, flows, name, expected):
        assert list(flows[name][1].step_names) == expected

    def test_only_identification_and_special_run_the_triage(self, flows):
        assert {name for name, (
            _,
            flow,
        ) in flows.items() if "triage_specialist" in flow.step_names} == {
            "identification",
            "special",
        }

    def test_every_step_of_a_flow_is_a_declared_step_and_none_runs_once_per_action(self, flows, steps):
        for name, (_, flow) in flows.items():
            for step_name in flow.step_names:
                assert step_name in steps, (name, step_name)
                assert steps[step_name].kind is not StepKind.LLM_PER_ACTION, (
                    name,
                    step_name,
                )     # only the action executor runs those

    def test_the_result_comes_from_the_last_step_of_each_flow(self, flows):
        assert {name: flow.result_from.value == flow.step_names[-1] for name, (
            _,
            flow,
        ) in flows.items()} == {name: True for name in flows}

    def test_a_step_that_can_pause_is_a_step_that_calls_a_model_and_can_say_next_step(self, flows, steps):
        for name, (_, flow) in flows.items():
            for ref in flow.steps:
                if ref.pause_if is not None:
                    step = steps[ref.step.value]
                    written_names = {field.value for field in step.writes}
                    assert step.kind is StepKind.LLM and "next_step" in written_names, (
                        name,
                        ref.step.value,
                    )

    def test_no_real_flow_limits_tools_or_models_yet(self, flows):
        assert all(flow.tools is None and flow.models is None for _, flow in flows.values())
