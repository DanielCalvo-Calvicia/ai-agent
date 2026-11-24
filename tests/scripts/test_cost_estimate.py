"""The estimate of what one message costs, per step, for a plan of a given size (ported from `old/tests/test_cost_estimate.py`, T-10.15)."""
import pytest

from scripts.tables.cost_estimate import DOC_PATH as DOC, ACTION_REPR, ANSWER_TOKENS, PARENT_ANSWER_TOKENS, PROMPT, THINKING, THINKING_FACTOR, choice_single, choice_strongest, markdown, price, rows_for, total_row, usage
from scripts.tables.model_table import load_models

STEP_NAMES = tuple(load_models()["steps"])


def by_step(usages):
    return {step_usage.step: step_usage for step_usage in usages}


class TestTheSizeOfThePlan:
    def test_five_actions_of_five_subactions_are_thirty_actions(self):
        usage_by_step = by_step(usage(5, 5, 5))
        assert usage_by_step["cognitive_worker"].calls == 25            # 30 actions, 5 of them use a tool
        assert usage_by_step["mcp_operator"].calls == 5 and usage_by_step["data_engineer"].calls == 5
        assert sum(step_usage.calls for step_usage in usage_by_step.values()) == 40       # 1 + 1 + 1 + 25 + 5 + 5 + 1 + 1

    def test_without_tools_the_tool_steps_cost_nothing(self):
        usage_by_step = by_step(usage(5, 5, 0))
        assert usage_by_step["cognitive_worker"].calls == 30
        assert usage_by_step["mcp_operator"].calls == usage_by_step["data_engineer"].calls == 0 and usage_by_step["mcp_operator"].input_tokens == 0

    def test_tools_run_in_subactions_only(self):
        usage_by_step = by_step(usage(
            2,
            1,
            99,
        ))                        # 4 actions: 2 parents, 2 leaves
        assert usage_by_step["mcp_operator"].calls == 2 and usage_by_step["cognitive_worker"].calls == 2

    def test_the_questions_to_the_user_are_not_part_of_a_plan(self):
        usage_by_step = by_step(usage())
        assert usage_by_step["answer_checker"].calls == 0 and usage_by_step["user_clarification"].calls == 0

    def test_a_bigger_plan_costs_more_tokens_in_every_growing_step(self):
        small, big = by_step(usage(2, 2, 0)), by_step(usage(5, 5, 0))
        for step in (
            "project_manager",
            "safety_quality_gatekeeper",
            "cognitive_worker",
            "draft_writer",
        ):
            assert big[step].input_tokens + big[step].output_tokens > small[step].input_tokens + small[step].output_tokens

    def test_the_gate_and_the_draft_read_every_action(self):
        usage_by_step = by_step(usage(5, 5, 5))
        assert usage_by_step["safety_quality_gatekeeper"].input_tokens == PROMPT["safety_quality_gatekeeper"] + ACTION_REPR * 30
        assert usage_by_step["draft_writer"].input_tokens == PROMPT["draft_writer"] + ACTION_REPR * 30 + 30 * ANSWER_TOKENS

    def test_a_parent_reads_the_outputs_of_its_subactions(self):
        usage_by_step = by_step(usage(1, 5, 0))                         # 1 parent, 5 leaves
        expected_in = 5 * (PROMPT["cognitive_worker"] + ANSWER_TOKENS) + (PROMPT["cognitive_worker"] + 5 * ANSWER_TOKENS)
        assert usage_by_step["cognitive_worker"].input_tokens == expected_in
        assert usage_by_step["cognitive_worker"].output_tokens == 5 * ANSWER_TOKENS + PARENT_ANSWER_TOKENS


class TestThePrice:
    MODEL = {"id": "gemini-3.5-flash-lite", "input": 0.30, "output": 2.50, "price_note": ""}

    def test_visible_cost(self):
        step_usage = by_step(usage())["cognitive_worker"]
        expected = (step_usage.input_tokens * 0.30 + step_usage.output_tokens * 2.50) / 1e6
        assert price(self.MODEL, step_usage, with_thinking=False) == pytest.approx(expected)

    def test_thinking_adds_output_tokens_per_call(self):
        step_usage = by_step(usage())["cognitive_worker"]
        extra = THINKING["cognitive_worker"] * THINKING_FACTOR["gemini-3.5-flash-lite"] * step_usage.calls * 2.50 / 1e6
        assert price(
            self.MODEL,
            step_usage,
            True,
        ) - price(
            self.MODEL,
            step_usage,
            False,
        ) == pytest.approx(extra)

    def test_a_model_that_does_not_think_adds_nothing(self):
        lite = {"id": "gemini-3.1-flash-lite", "input": 0.25, "output": 1.50, "price_note": ""}
        step_usage = by_step(usage())["project_manager"]
        assert price(lite, step_usage, True) == price(lite, step_usage, False)

    def test_only_the_models_with_a_price_change_double_in_2027(self):
        step_usage = by_step(usage())["cognitive_worker"]
        promo = {
            "id": "gemini-3.8-flash",
            "input": 0.75,
            "output": 3.75,
            "price_note": "until 2026-12-31. From 2027-01-01: 1.50 in",
        }
        assert price(
            promo,
            step_usage,
            False,
            True,
        ) == pytest.approx(2 * price(
            promo,
            step_usage,
            False,
            False,
        ))
        assert price(
            self.MODEL,
            step_usage,
            False,
            True,
        ) == price(
            self.MODEL,
            step_usage,
            False,
            False,
        )

    def test_a_step_with_no_calls_costs_nothing(self):
        assert price(
            self.MODEL,
            by_step(usage())["answer_checker"],
            True,
        ) == 0


class TestTheScenarios:
    data = load_models()

    def test_every_step_and_model_has_a_thinking_guess(self):
        assert set(THINKING) == set(STEP_NAMES)
        assert {model["id"] for model in self.data["models"]} <= set(THINKING_FACTOR)

    def test_the_strongest_choice_is_the_last_best_model_of_each_step(self):
        choice = choice_strongest(self.data)
        assert choice["project_manager"]["id"] == "gemini-3.1-pro-preview"
        assert choice["cognitive_worker"]["id"] == "gemini-3.8-flash"
        assert choice["data_engineer"]["id"] == "gemini-3.1-flash-lite"

    def test_the_strongest_model_everywhere_costs_more_than_the_strongest_per_step(self):
        usages = usage()
        strongest = total_row(rows_for(
            choice_strongest(self.data),
            usages,
        ))
        pro = total_row(rows_for(
            choice_single(self.data, "gemini-3.1-pro-preview"),
            usages,
        ))
        lite = total_row(rows_for(
            choice_single(self.data, "gemini-3.1-flash-lite"),
            usages,
        ))
        assert lite["visible"] < strongest["visible"] < pro["visible"]
        assert all(scenario_total["thinking"] >= scenario_total["visible"] for scenario_total in (
            strongest,
            pro,
            lite,
        ))

    def test_the_total_is_the_sum_of_the_steps(self):
        rows = rows_for(
            choice_strongest(self.data),
            usage(),
        )
        assert total_row(rows)["visible"] == pytest.approx(sum(row["visible"] for row in rows))

    def test_the_document_is_up_to_date(self):
        assert open(DOC, encoding="utf-8").read() == markdown(self.data), \
            "run: windows\\Scripts\\python.exe tests\\manual\\estimate_cost.py --write"

    def test_the_document_shows_every_step_in_every_scenario(self):
        text = open(DOC, encoding="utf-8").read()
        for title in (
            "## A. The strongest model of each step",
            "## B. `gemini-3.1-pro-preview` on every step",
            "## C. For comparison",
        ):
            section = text.split(title)[1].split("\n## ")[0]
            assert all(f"| {step} |" in section for step in STEP_NAMES), title
            assert "**Total for one message**" in section and "1,000 messages" in section
