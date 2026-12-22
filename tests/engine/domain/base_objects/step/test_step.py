"""T-09.6: the declaration of a step (base_objects/step). The rules each kind must follow are the ones of `_check_runnable` and `_check_step_def` of the old
assemble.py that need no file and no other object; the 16 real `step_defs/*.json` are a contract. Cases that need the files of the repository (the prompt
exists, the schema file exists, a function exists, a number is not shared) are the application's checks and stay with it."""
import copy
import dataclasses
import glob
import json
import os

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.value_objects.selected_model import get_selected_model
from engine.domain.base_objects.model_set.value_objects.model_price import ModelPrice
from engine.domain.base_objects.step import Step
from engine.domain.base_objects.step.step import KNOWN_KEYS
from engine.domain.base_objects.step.value_objects.step_kind import StepKind
from tests.architecture.domain_guard.layout_rules import PROJECT_ROOT
from tests.support.flat_resources import RESOURCES_VIEW

LLM = {
    "name": "writer",
    "kind": "llm",
    "legacy_id": 99,
    "group": "common",
    "prompt": {"file": "prompts/x.txt"},
    "default_models": ["gemini-3.1-flash-lite"],
    "intent": {"primary": "information_request", "secondary": [], "confidence": 0.9},
    "format_name": "writer_format",
    "answer": {
        "required": ["user_goal"],
        "pieces": [{
            "name": "user_goal",
            "file": "general/user_goal/user_goal.schema.json",
            "key": "user_goal",
        }],
    },
    "reads": ["message", "actions?", {"user_message": "message"}],
    "writes": ["user_goal"],
}
PER_ACTION = {
    **LLM,
    "name": "worker",
    "kind": "llm_per_action",
    "for_each": "actions",
    "answer": {"schema_file": "general/actions/actions.schema.json"},
}
CODE = {
    "name": "caller",
    "kind": "code",
    "legacy_id": 98,
    "group": "fast",
    "function": "tool_caller",
    "reads": ["actions"],
    "writes": ["actions"],
}


def _without(step_fields, *keys):
    kept_fields = {}
    for key, field_value in step_fields.items():
        if key not in keys:
            kept_fields[key] = field_value
    return kept_fields


class TestAnLlmStep:
    def test_it_is_read_from_its_declaration(self):
        step = Step.from_dict(LLM)
        assert step.name.value == "writer" and step.kind is StepKind.LLM and step.id.value == 99 and step.group.value == "common"
        assert step.prompt.file == "prompts/x.txt" and step.default_models.first.id == "gemini-3.1-flash-lite"
        assert step.intent.primary.value == "information_request" and step.format_name.value == "writer_format"
        reads = []
        for read in step.reads:
            reads.append((
                read.key,
                read.field.value,
                read.optional,
            ))
        assert reads == [
            ("message", "message", False),
            ("actions", "actions", True),
            ("user_message", "message", False),
        ]
        assert [field.value for field in step.writes] == ["user_goal"] and step.function is None and step.functions.is_empty()

    def test_it_is_written_as_it_was_read(self):
        assert Step.from_dict(LLM).to_dict() == LLM

    @pytest.mark.parametrize("key", ["prompt", "default_models", "intent", "format_name", "answer"])
    def test_it_needs_a_prompt_models_an_intent_a_format_and_an_answer(self, key):
        with pytest.raises(InvalidValue, match=f"needs .*{key}"):
            Step.from_dict(_without(LLM, key))

    def test_it_does_not_name_a_code_function(self):
        with pytest.raises(InvalidValue, match="`function` is for code steps"):
            Step.from_dict({**LLM, "function": "x"})

    def test_it_has_no_for_each(self):
        with pytest.raises(InvalidValue, match="for_each is for a step run once per action"):
            Step.from_dict({**LLM, "for_each": "actions"})

    def test_an_inline_prompt_is_not_supported_yet(self):
        with pytest.raises(InvalidValue, match="an inline text is not supported yet"):
            Step.from_dict({**LLM, "prompt": {"text": "inline"}})

    def test_the_prompt_must_be_a_file_under_prompts(self):
        with pytest.raises(InvalidValue, match="under prompts/"):
            Step.from_dict({**LLM, "prompt": {"file": "elsewhere/x.txt"}})

    @pytest.mark.parametrize("tools", ["dynamics", ["a"], {"server": ["a"]}])
    def test_tools_that_are_not_an_object_with_servers_and_tools_are_refused_not_ignored(self, tools):
        with pytest.raises(InvalidValue):
            Step.from_dict({**LLM, "tools": tools})

    def test_it_can_name_functions_and_always_write_and_limit_its_tools(self):
        step = Step.from_dict({
            **LLM,
            "functions": {"input": "message_with_history"},
            "write_always": True,
            "tools": {"servers": ["s"]},
            "data": {"reads": ["x"]},
        })
        assert step.functions.input.value == "message_with_history" and step.write_always is True
        assert step.tools.servers == frozenset({"s"}) and step.data_reads == ("x",)
        assert Step.from_dict(step.to_dict()) == step


class TestAStepRunOncePerAction:
    def test_it_is_read_and_written_as_it_was(self):
        step = Step.from_dict(PER_ACTION)
        assert step.kind is StepKind.LLM_PER_ACTION and step.for_each.value == "actions" and step.answer.schema_file == "general/actions/actions.schema.json"
        assert step.to_dict() == PER_ACTION

    def test_it_must_say_what_it_runs_for_each_of(self):
        with pytest.raises(InvalidValue, match='for_each must be "actions"'):
            Step.from_dict(_without(PER_ACTION, "for_each"))
        with pytest.raises(InvalidValue, match='for_each must be "actions"'):
            Step.from_dict({**PER_ACTION, "for_each": "intent"})

    def test_it_answers_with_the_actions_schema_file(self):
        # ported: "answer.schema_file must be the actions schema file"
        with pytest.raises(InvalidValue, match="answer.schema_file must be"):
            Step.from_dict({**PER_ACTION, "answer": LLM["answer"]})


class TestACodeStep:
    def test_it_is_read_and_written_as_it_was(self):
        step = Step.from_dict(CODE)
        assert step.kind is StepKind.CODE and step.function.value == "tool_caller" and step.prompt is None and step.default_models is None
        assert step.to_dict() == CODE

    def test_it_must_name_its_function(self):
        with pytest.raises(InvalidValue, match="a code step must name its function"):
            Step.from_dict(_without(CODE, "function"))

    @pytest.mark.parametrize(
        "extra",
        [
            {"prompt": {"file": "prompts/x.txt"}},
            {"default_models": ["gemini-3.1-flash-lite"]},
            {"intent": LLM["intent"]},
            {"format_name": "f"},
            {"answer": LLM["answer"]},
            {"for_each": "actions"},
            {"functions": {"input": "x"}},
        ],
    )
    def test_it_has_no_model_and_no_prompt(self, extra):
        with pytest.raises(InvalidValue, match="a code step has no model and no prompt"):
            Step.from_dict({**CODE, **extra})


class TestWhatAnyDeclarationMustBe:
    """Ported from `TestWhatAssemblyRefuses` of old/tests/test_step_declarations.py: the cases that need no file."""

    @pytest.mark.parametrize(
        "changes, message",
        [
            ({"reads": [["user_goal"]]}, "must be a field name"),
            ({"legacy_id": "7"}, "legacy_id must be a whole number"),
            ({"group": "nowhere"}, "is not one of"),
            ({"kind": "python"}, "is not one of"),
            ({"default_models": ["not-a-model"]}, "is not a model of the catalog"),
            ({"intent": {"primary": 1}}, "is not one of"),
            ({"format_name": ""}, "format_name cannot be empty"),
            (
                {"answer": {"required": ["other"], "pieces": LLM["answer"]["pieces"]}},
                "answer.required must name pieces of the answer",
            ),
            ({"functions": {"output": "message_with_history"}}, "unknown key 'output'"),
            ({"surprise": 1}, "unknown key 'surprise'"),
        ],
    )
    def test_a_wrong_declaration_is_refused_and_says_what_is_wrong(self, changes, message):
        with pytest.raises(InvalidValue, match=message):
            Step.from_dict({**LLM, **changes})

    @pytest.mark.parametrize("key", ["kind", "legacy_id", "group", "reads", "writes"])
    def test_these_keys_are_needed(self, key):
        with pytest.raises(InvalidValue, match=f"needs `{key}`"):
            Step.from_dict(_without(LLM, key))

    def test_reads_and_writes_are_lists(self):
        with pytest.raises(InvalidValue, match="reads and writes must be lists"):
            Step.from_dict({**LLM, "reads": "message"})

    def test_a_key_used_twice_in_the_reads_or_a_field_written_twice_is_refused(self):
        with pytest.raises(InvalidValue, match="a key is used twice"):
            Step.from_dict({**LLM, "reads": ["message", {"message": "history"}]})
        with pytest.raises(InvalidValue, match="a field is listed twice"):
            Step.from_dict({**LLM, "writes": ["user_goal", "user_goal"]})

    def test_data_is_reserved_and_only_its_shape_is_checked(self):
        with pytest.raises(InvalidValue, match="data must be an object with only `reads`"):
            Step.from_dict({**LLM, "data": {"other": []}})
        with pytest.raises(InvalidValue, match="data.reads must be a list of texts"):
            Step.from_dict({**LLM, "data": {"reads": [1]}})

    def test_write_always_is_true_or_false(self):
        with pytest.raises(InvalidValue, match="write_always"):
            Step.from_dict({**LLM, "write_always": "yes"})

    def test_the_name_can_be_given_apart_from_the_file(self):
        assert Step.from_dict(
            _without(LLM, "name"),
            "from-the-file-name",
        ).name.value == "from-the-file-name"
        with pytest.raises(InvalidValue, match="Step name"):
            Step.from_dict(_without(LLM, "name"))

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            Step.from_dict(LLM).kind = StepKind.CODE

    def test_the_known_keys_are_the_ones_the_old_assembly_accepted(self):
        assert set(KNOWN_KEYS) == {
            "schema_version",
            "name",
            "about",
            "kind",
            "legacy_id",
            "group",
            "prompt",
            "answer",
            "reads",
            "writes",
            "write_always",
            "data",
            "tools",
            "default_models",
            "intent",
            "format_name",
            "for_each",
            "function",
            "functions",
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
def declarations():
    found = {}
    for path in sorted(glob.glob(os.path.join(
        str(RESOURCES_VIEW),
        "step_defs",
        "*.json",
    ))):
        name = os.path.basename(path)[:-5]
        found[name] = (
            _read(
                "step_defs",
                os.path.basename(path),
            ),
            Step.from_dict(
                _read(
                    "step_defs",
                    os.path.basename(path),
                ),
                name,
            ),
        )
    return found


def _names_where(declarations, kind):
    names = set()
    for name, (_, step) in declarations.items():
        if step.kind is kind:
            names.add(name)
    return names


class TestTheStepsOfTheRepository:
    def test_all_sixteen_load(self, declarations):
        assert len(declarations) == 16 and all(step.name.value == name for name, (
            _,
            step,
        ) in declarations.items())

    def test_each_is_written_as_its_file_has_it(self, declarations):
        for name, (raw, step) in declarations.items():
            expected = {}
            for key, field_value in raw.items():
                if key != "schema_version":
                    expected[key] = field_value
            assert step.to_dict() == expected, name

    def test_no_two_steps_share_a_number(self, declarations):
        ids = [step.id.value for _, step in declarations.values()]
        assert len(ids) == len(set(ids))

    def test_the_kinds_are_nine_models_three_per_action_and_four_code(self, declarations):
        kinds = [step.kind.value for _, step in declarations.values()]
        assert (kinds.count("llm"), kinds.count("llm_per_action"), kinds.count("code")) == (9, 3, 4)
        assert _names_where(declarations, StepKind.LLM_PER_ACTION) == {
            "cognitive_worker",
            "data_engineer",
            "mcp_operator",
        }
        assert _names_where(declarations, StepKind.CODE) == {
            "action_executor",
            "gesture_builder",
            "motion_validator",
            "tool_caller",
        }

    def test_the_models_of_a_step_are_in_the_catalog_and_priced(self, declarations):
        prices = {}
        for file_name in (
            "gemini_models.json",
            "other_models.json",
        ):
            catalog_models = _read(
                "config",
                file_name,
            )["models"]
            for entry in catalog_models:
                prices[entry["id"]] = ModelPrice.from_entry(entry)
        for name, (_, step) in declarations.items():
            if step.default_models is not None:
                assert all(get_selected_model(model_id).id in prices for model_id in step.default_models.ids()), name

    def test_every_prompt_is_a_file_that_exists(self, declarations):
        for name, (_, step) in declarations.items():
            if step.prompt is not None:
                assert os.path.isfile(os.path.join(
                    str(RESOURCES_VIEW),
                    step.prompt.file,
                )), name

    def test_what_a_step_reads_and_writes_are_fields_of_the_closed_catalog(self, declarations):
        catalog = set(_read("config", "state_fields.json")["fields"])
        for name, (_, step) in declarations.items():
            assert {read.field.value for read in step.reads} <= catalog, name
            assert {field.value for field in step.writes} <= catalog, name

    def test_the_three_steps_that_write_even_when_the_answer_leaves_it_out(self, declarations):
        always_writing = set()
        for name, (_, step) in declarations.items():
            if step.write_always:
                always_writing.add(name)
        assert always_writing == {
            "project_manager",
            "safety_quality_gatekeeper",
            "tool_selector",
        }

    def test_the_pieces_of_every_answer_name_a_file_that_exists(self, declarations):
        for name, (_, step) in declarations.items():
            if step.answer is None:
                continue
            files = []
            if step.answer.schema_file:
                files.append(step.answer.schema_file)
            else:
                for piece in step.answer.pieces:
                    files.append(piece.schema.file)
            for file in files:
                schema_path = os.path.join(
                    str(RESOURCES_VIEW),
                    "schema",
                    "response",
                    file,
                )
                assert os.path.isfile(schema_path), name

    def test_a_step_that_names_the_servers_asks_for_the_read_only_ones_or_all(self, declarations):
        asking = set()
        for name, (_, step) in declarations.items():
            if not step.answer:
                continue
            for piece in step.answer.pieces:
                if piece.mcp_servers:
                    asking.add((
                        name,
                        piece.mcp_servers,
                    ))
        assert asking == {("project_manager", True), ("tool_selector", "read_only")}

    def test_a_copy_of_a_declaration_is_the_same_step(self, declarations):
        raw, step = declarations["triage_specialist"]
        assert Step.from_dict(
            copy.deepcopy(raw),
            "triage_specialist",
        ) == step
