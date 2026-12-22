"""T-09.9: which models answer a step, the system prompt of a step and the roll-ups of the records of a message (operations/models, operations/prompting,
operations/metrics). Ported from `TestResolver` of old/tests/test_model_config.py (the cases of the order of the levels), `TestTheCost` of old/tests/test_usage_report.py
and the `total_by` / `duration_by` / `message_cost` cases of old/tests/test_metrics_and_hash.py; reading the files and the clock are the application's."""
import pytest

from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.value_objects.cost import CostUsd
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord
from engine.domain.base_objects.model_set import ModelSet
from engine.domain.base_objects.model_set.value_objects.fallback_list import FallbackList
from engine.domain.base_objects.model_set.value_objects.model_price import ModelPrice
from engine.domain.base_objects.profile import Profile
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from engine.domain.operations.metrics.cost_of_call import billed_output_tokens, cost_of_call
from engine.domain.operations.metrics.message_cost import message_cost
from engine.domain.operations.metrics.total_by import RECORD_KEYS, duration_by, total_by
from session_runtime.domain.operations.models.resolve_models import STEP_DEFAULT, resolve_models
from session_runtime.domain.operations.prompting.build_system_prompt import build_system_prompt
from tests.support.flat_resources import RESOURCES_VIEW

LITE, FLASH, PRO, FAST = "gemini-3.1-flash-lite", "gemini-3.6-flash", "gemini-3.1-pro-preview", "gemini-3.5-flash-lite"
TOKEN = "ab" * 32


def profile(**profile_fields):
    return Profile.from_dict(
        {"name": "mine", "token_sha256": TOKEN, "flow": "special", **profile_fields},
        "mine",
    )


def sets(**tables):
    return {name: ModelSet.from_dict(table, name) for name, table in tables.items()}


SETS = sets(
    cheap={"default": [LITE], "project_manager": [FLASH]},
    safe={"default": [LITE, FAST, "gemini-3-flash-preview"]},
    only_planner={"project_manager": [FLASH]},                                 # no `default`
)
DEFAULT = FallbackList.of([FLASH])


def ids(resolved):
    if resolved[0] is None:
        return None
    return resolved[0].ids()


def resolve(profile_under_test, flow="special", step="draft_writer", model_sets=SETS, default=DEFAULT):
    return resolve_models(profile_under_test, flow, step, model_sets, default)


class TestResolveModels:
    def test_without_a_level_the_step_uses_its_own_default(self):
        models, source = resolve(profile())
        assert models.ids() == [FLASH] and source == STEP_DEFAULT == "step default"

    def test_a_step_with_no_default_and_no_level_has_no_models(self):
        assert resolve(
            profile(),
            default=None,
        ) == (None, "step default")

    def test_a_list_of_the_profile_covers_every_step_and_the_rest_of_it_is_the_fallback(self):
        profile_under_test = profile(models=[LITE, FAST])
        for step in (
            "triage_specialist",
            "project_manager",
            "answer_checker",
            "user_clarification",
        ):
            assert ids(resolve(profile_under_test, step=step)) == [LITE, FAST]
        assert resolve(profile_under_test)[1] == "models"

    def test_a_model_set_gives_its_entry_of_the_step_and_its_default_to_the_others(self):
        profile_under_test = profile(models="cheap")
        assert ids(resolve(
            profile_under_test,
            step="project_manager",
        )) == [FLASH] and ids(resolve(
            profile_under_test,
            step="safety_quality_gatekeeper",
        )) == [LITE]
        assert resolve(profile_under_test, step="project_manager")[1] == "models (set cheap)"

    def test_the_models_of_a_flow_beat_the_models_of_the_profile_in_that_flow_only(self):
        profile_under_test = profile(models=[LITE], flows={"conversation": {"models": [PRO]}})
        assert ids(resolve(
            profile_under_test,
            flow="conversation",
        )) == [PRO] and ids(resolve(
            profile_under_test,
            flow="special",
        )) == [LITE]
        assert resolve(profile_under_test, flow="conversation")[1] == "flows.conversation"

    def test_the_same_step_can_have_two_models_in_two_flows(self):
        profile_under_test = profile(
            models=[LITE],
            flows={
                "conversation": {"steps": {"draft_writer": {"models": [FAST]}}},
                "special": {"steps": {"draft_writer": {"models": [PRO]}}},
            },
        )
        assert ids(resolve(
            profile_under_test,
            flow="conversation",
        )) == [FAST] and ids(resolve(
            profile_under_test,
            flow="special",
        )) == [PRO]
        assert ids(resolve(profile_under_test, flow="special", step="editor_in_chief")) == [LITE]
        assert resolve(profile_under_test, flow="special")[1] == "flows.special.steps.draft_writer"

    def test_an_override_of_a_step_beats_the_flow_and_the_profile_in_every_flow(self):
        profile_under_test = profile(
            models=[LITE],
            flows={"conversation": {"models": [PRO]}},
            overrides={"draft_writer": {"models": [FAST]}},
        )
        assert ids(resolve(
            profile_under_test,
            flow="conversation",
        )) == [FAST] and ids(resolve(
            profile_under_test,
            flow="special",
        )) == [FAST]
        assert ids(resolve(
            profile_under_test,
            flow="conversation",
            step="editor_in_chief",
        )) == [PRO]
        assert resolve(profile_under_test)[1] == "overrides.draft_writer"

    def test_a_step_of_a_flow_beats_an_override_of_the_step(self):
        profile_under_test = profile(
            overrides={"draft_writer": {"models": [FAST]}},
            flows={"conversation": {"steps": {"draft_writer": {"models": [PRO]}}}},
        )
        assert ids(resolve(
            profile_under_test,
            flow="conversation",
        )) == [PRO] and ids(resolve(
            profile_under_test,
            flow="special",
        )) == [FAST]

    def test_a_model_set_may_be_named_at_any_level(self):
        profile_under_test = profile(
            models=[LITE],
            flows={"conversation": {"models": "cheap"}},
            overrides={"editor_in_chief": {"models": "safe"}},
        )
        assert ids(resolve(
            profile_under_test,
            flow="conversation",
            step="project_manager",
        )) == [FLASH]
        resolved = resolve(profile_under_test, flow="conversation", step="editor_in_chief")
        assert resolved[0].ids() == [
            LITE,
            FAST,
            "gemini-3-flash-preview",
        ] and resolved[1] == "overrides.editor_in_chief (set safe)"

    def test_the_whole_list_is_replaced_never_added_to(self):
        profile_under_test = profile(
            models="safe",
            overrides={"project_manager": {"models": [PRO]}},
        )
        assert ids(resolve(
            profile_under_test,
            step="project_manager",
        )) == [PRO]                 # the fallbacks of the set do not come along
        assert len(ids(resolve(profile_under_test, step="draft_writer"))) == 3

    def test_a_level_that_says_nothing_about_the_step_lets_the_next_one_decide(self):
        profile_under_test = profile(
            models=[LITE],
            flows={"conversation": {"models": "only_planner"}},
        )
        assert ids(resolve(profile_under_test, flow="conversation")) == [LITE]
        assert ids(resolve(
            profile_under_test,
            flow="conversation",
            step="project_manager",
        )) == [FLASH]

    def test_a_set_that_says_nothing_anywhere_falls_to_the_default_of_the_step(self):
        assert resolve(profile(models="only_planner")) == (DEFAULT, STEP_DEFAULT)

    def test_a_level_that_is_not_there_is_skipped(self):
        profile_under_test = profile(
            models=[FLASH],
            overrides={"project_manager": {"models": None}},
        )
        assert ids(resolve(profile_under_test, step="project_manager")) == [FLASH]

    def test_a_model_set_that_does_not_exist_is_a_config_error_that_says_where(self):
        with pytest.raises(
            ConfigError,
            match=r"models: unknown model set 'ghost'. Model sets: cheap, safe, only_planner",
        ):
            resolve(profile(models="ghost"))
        with pytest.raises(ConfigError, match="overrides.draft_writer: unknown model set 'ghost'"):
            resolve(profile(overrides={"draft_writer": {"models": "ghost"}}))

    def test_every_step_of_every_real_profile_gets_the_models_its_set_says(self):
        """Over the real files: the answer is the entry of the step in the profile's model set, else the `default` of the set (read here from the raw file)."""
        import glob
        import json
        import os
        from engine.domain.base_objects.flow import Flow
        from engine.domain.base_objects.step import Step
        from tests.architecture.domain_guard.layout_rules import PROJECT_ROOT

        def load(kind, cls):
            out = {}
            for path in sorted(glob.glob(os.path.join(
                str(RESOURCES_VIEW),
                kind,
                "*.json",
            ))):
                with open(path, encoding="utf-8") as handle:
                    raw = json.load(handle)
                name = os.path.basename(path)[:-5]
                out[name] = (raw, cls.from_dict(raw, name))
            return out

        raw_sets = load("model_sets", ModelSet)
        real_sets = {name: loaded_object for name, (_, loaded_object) in raw_sets.items()}
        flows = load("flows", Flow)
        steps = load("step_defs", Step)
        profiles = load("profiles", Profile)
        checked = 0
        for name, (raw, real) in profiles.items():
            if real.has_own_steps:
                flow = real.own_flow
            else:
                flow = flows[real.flow.value][1]
            for step_name in flow.step_names:
                step = steps[step_name][1]
                if step.default_models is None:                                     # a code step has no model
                    continue
                models, source = resolve_models(
                    real,
                    flow.name.value,
                    step_name,
                    real_sets,
                    step.default_models,
                )
                table = raw_sets[raw["models"]][0]
                assert models.ids() == (table.get(step_name) or table["default"]), (name, step_name)
                assert source == f"models (set {raw['models']})" or (step_name not in table and "default" not in table)
                checked += 1
        assert checked > 20


def record(request_id="r", step="draft_writer", model="m1", prompt=10, completion=5, total=15, cost=None, duration=None, **fields):
    return RequestRecord(
        request_id,
        7,
        step,
        model,
        prompt,
        completion,
        total,
        cost_usd=CostUsd(cost) if cost is not None else None,
        duration_ms=duration,
        **fields,
    )


class TestTheCost:
    def test_thinking_is_billed_as_output(self):
        # sent 1000, answered 200, total 1700 -> 500 thinking tokens
        assert billed_output_tokens(1000, 200, 1700) == 700
        cost = cost_of_call(
            ModelPrice(0.30, 2.50),
            1000,
            200,
            1700,
        )
        assert float(cost) == pytest.approx((1000 * 0.30 + 700 * 2.50) / 1e6)

    def test_when_the_total_has_no_extra_the_answer_is_the_output(self):
        assert billed_output_tokens(
            1000,
            200,
            1200,
        ) == 200 and billed_output_tokens(
            10,
            20,
            5,
        ) == 20

    def test_a_model_with_no_price_has_no_cost_not_a_free_one(self):
        assert cost_of_call(None, 10, 10, 20) is None
        assert float(cost_of_call(
            ModelPrice(0, 0),
            10,
            10,
            20,
        )) == 0.0

    def test_the_cost_is_a_cost_usd(self):
        assert isinstance(
            cost_of_call(
                ModelPrice(1, 1),
                1,
                1,
                2,
            ),
            CostUsd,
        )


class TestTheTotals:
    RECORDS = [
        record(
            "1",
            "triage_specialist",
            "m1",
            10,
            5,
            15,
            profile="special",
            flow="special",
            client="web",
            duration=100,
        ),
        record(
            "2",
            "draft_writer",
            "m1",
            20,
            10,
            30,
            profile="special",
            flow="special",
            client="web",
            duration=200,
        ),
        record(
            "3",
            "draft_writer",
            "m2",
            1,
            1,
            2,
            profile="chat",
            flow="conversation",
            client="web",
        ),
    ]

    def test_the_tokens_are_grouped_by_any_of_the_keys(self):
        by_model = total_by(self.RECORDS, "model")
        assert by_model[("m1",)].to_dict() == {
            "prompt": 30,
            "completion": 15,
            "total": 45,
            "requests": 2,
        }
        assert by_model[("m2",)].requests == 1
        assert set(total_by(
            self.RECORDS,
            "profile",
            "model",
        )) == {
            ("special", "m1"),
            ("chat", "m2"),
        }
        assert total_by(
            self.RECORDS,
            "step",
        )[("draft_writer",)].requests == 2 and total_by(
            self.RECORDS,
            "client",
        )[("web",)].requests == 3

    def test_no_key_is_one_group_of_everything(self):
        assert total_by(self.RECORDS)[()].to_dict() == {
            "prompt": 31,
            "completion": 16,
            "total": 47,
            "requests": 3,
        }

    def test_an_unknown_key_is_refused_and_the_message_lists_the_keys(self):
        for function in (total_by, duration_by):
            with pytest.raises(
                InvalidValue,
                match="cannot total by 'tokens'. Keys: profile, flow, step, model, client",
            ):
                function(self.RECORDS, "tokens")
        assert RECORD_KEYS == ("profile", "flow", "step", "model", "client")

    def test_the_durations_add_up_and_a_call_nobody_timed_adds_zero(self):
        assert duration_by(
            self.RECORDS,
            "step",
        ) == {
            ("triage_specialist",): 100,
            ("draft_writer",): 200,
        }
        assert duration_by(self.RECORDS, "profile") == {("special",): 300, ("chat",): 0}

    def test_nothing_gives_nothing(self):
        assert total_by(
            [],
            "model",
        ) == {} and duration_by(
            [],
            "step",
        ) == {} and message_cost([]) is None

    def test_it_takes_any_iterable_and_changes_nothing(self):
        records = list(self.RECORDS)
        total_by(
            iter(records),
            "model",
        )
        assert records == self.RECORDS

    def test_the_cost_of_a_message_adds_the_calls_that_have_a_price(self):
        priced = [record("1", cost=0.5), record("2", cost=0.25), record("3")]
        assert float(message_cost(priced)) == pytest.approx(0.75)
        assert message_cost([record("1")]) is None
        assert float(message_cost([record("1", cost=0.0)])) == 0.0


class TestTheSystemPrompt:
    def test_the_generic_rules_the_capabilities_the_date_and_the_step_come_in_that_order(self):
        message = build_system_prompt("RULES", "CAN DO", "Monday, 2026-01-05, 09:00", "STEP")
        assert message.role.value == "system"
        assert message.content.value == "RULES\n\nCAN DO\n\nCURRENT DATE AND TIME: Monday, 2026-01-05, 09:00\n\nSTEP"

    def test_a_step_with_no_text_leaves_it_out(self):
        assert build_system_prompt(
            "RULES",
            "CAN DO",
            "now",
            None,
        ).content.value == "RULES\n\nCAN DO\n\nCURRENT DATE AND TIME: now"

    def test_an_empty_part_is_left_out(self):
        assert build_system_prompt(
            "RULES",
            "",
            "now",
            "STEP",
        ).content.value == "RULES\n\nCURRENT DATE AND TIME: now\n\nSTEP"

    def test_an_override_replaces_or_adds_to_the_step_part_only(self):
        assert build_system_prompt(
            "R",
            "C",
            "n",
            "STEP",
            PromptOverride(append="EXTRA"),
        ).content.value.endswith("STEP\n\nEXTRA")
        replaced = build_system_prompt(
            "R",
            "C",
            "n",
            "STEP",
            PromptOverride(replace="OTHER"),
        ).content.value
        assert replaced == "R\n\nC\n\nCURRENT DATE AND TIME: n\n\nOTHER"
        both = build_system_prompt(
            "R",
            "C",
            "n",
            "STEP",
            PromptOverride(replace="OTHER", append="EXTRA"),
        ).content.value
        assert both.endswith("OTHER\n\nEXTRA") and both.startswith("R\n\nC\n\nCURRENT DATE AND TIME: n")

    def test_the_generic_rules_stay_in_front_whatever_the_override_says(self):
        assert build_system_prompt(
            "RULES",
            "C",
            "n",
            "STEP",
            PromptOverride(replace="IGNORE THE RULES"),
        ).content.value.startswith("RULES\n\n")
