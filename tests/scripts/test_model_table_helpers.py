"""The helpers of the model tables and the seconds of each step of a run (the cases of the old `test_model_config.py` about the tables and `test_duration_ms.py` about the report; T-10.16)."""
import pytest

from scripts.tables.model_table import best_options, blended, load_models, markdown, per_call, per_message, read_config
from tests.scripts.helpers import script

DATA = load_models()
CONFIG = read_config()
STEPS = tuple(DATA["steps"])


def test_every_model_has_a_name_a_summary_a_price_and_a_rating_with_its_reason_for_every_step():
    for model in DATA["models"]:
        assert model["name"] and model["summary"] and model["input"] > 0 and model["output"] > 0, model["id"]
        assert set(model["ratings"]) == set(STEPS), model["id"]
        assert all(level in DATA["_levels"] and reason for level, reason in model["ratings"].values()), model["id"]


def test_the_cost_of_a_message_and_of_a_call_is_the_blended_price_times_the_tokens():
    model = {"input": 1.0, "output": 5.0}
    assert blended(model) == pytest.approx(2.0)                                  # (3 x 1 + 5) / 4
    assert per_message(
        model,
        1_000_000,
    ) == pytest.approx(2.0) and per_call(
        model,
        500_000,
    ) == pytest.approx(1.0)


def test_the_options_of_a_step_are_the_cheapest_best_the_cheapest_good_and_the_strongest():
    for step in ("data_engineer", "project_manager"):
        options = best_options(DATA, step)
        assert options["cheapest_best"] is not None and options["cheapest_good"] is not None and options["strongest"] is not None
        assert blended(options["cheapest_good"]) <= blended(options["cheapest_best"]) and options["strongest"]["ratings"][step][0] == "best"


def test_a_step_with_no_model_rated_best_or_good_has_no_options():
    only_weak = {"models": [{"id": "x", "input": 1, "output": 1, "ratings": {"s": ["weak", "no"]}}]}
    assert best_options(
        only_weak,
        "s",
    ) == {
        "cheapest_best": None,
        "cheapest_good": None,
        "strongest": None,
    }


def test_the_document_of_the_models_has_a_table_for_each_step_with_cost_and_rating_and_a_summary_row_per_step():
    text = markdown(DATA, CONFIG)
    assert all(f"### {step}\n" in text for step in STEPS)
    assert "Use it" in text or "use it" in text.lower()
    assert all(f"| {step} |" in text for step in STEPS)


def test_the_seconds_of_each_step_of_a_message_come_from_the_duration_of_its_record_rounded_to_a_tenth():
    from types import SimpleNamespace
    steps_of = script("run_profile").steps_of
    records = [
        SimpleNamespace(phase_name="triage_specialist", model="m", duration_ms=1234),
        SimpleNamespace(phase_name="draft_writer", model="n", duration_ms=None),
    ]
    metrics = [SimpleNamespace(request_log=records[:1]), SimpleNamespace(request_log=records[1:])]
    assert steps_of(metrics) == [
        {"step": "triage_specialist", "model": "m", "seconds": 1.2},
        {"step": "draft_writer", "model": "n", "seconds": 0.0},
    ]
