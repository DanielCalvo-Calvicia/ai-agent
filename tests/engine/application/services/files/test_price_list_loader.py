"""T-10.4: the price files of `config/`, read through the resource port (the cases of `load_prices` of the old `test_usage_report.py`)."""
import pytest

from engine.application.services.files import price_list_loader
from engine.application.services.files.price_list_loader import PriceListLoader
from tests.support.fakes import FakeResources
from tests.support.flat_resources import RESOURCES_VIEW

GEMINI = {"models": [{"id": "gemini-x", "input": 0.1, "output": 0.4, "note": "free tier"}]}
OTHER = {"models": [{"id": "claude-y", "input": "1.0", "output": "5.0"}]}


class _Logger:
    calls: list

    def __init__(self):
        self.calls = []

    def warning(self, message, **fields):
        self.calls.append((message, fields))


def test_the_prices_of_both_files_are_merged():
    prices = PriceListLoader(FakeResources({
        "config/gemini_models.json": GEMINI,
        "config/other_models.json": OTHER,
    })).load()
    assert len(prices) == 2 and prices.price_of("gemini-x").output_per_million == 0.4 and prices.price_of("claude-y").input_per_million == 1.0


def test_a_missing_file_gives_fewer_models_with_a_warning_and_never_a_free_one(monkeypatch):
    logger = _Logger()
    monkeypatch.setattr(price_list_loader, "logger", logger)
    prices = PriceListLoader(FakeResources({"config/gemini_models.json": GEMINI})).load()
    assert "gemini-x" in prices and "claude-y" not in prices and prices.price_of("claude-y") is None
    assert logger.calls == [(
        "A price file could not be used, its models have no cost",
        {"file": "config/other_models.json"},
    )]


@pytest.mark.parametrize(
    "bad",
    [
        "not json {",
        {"models": [{"id": "x", "input": "cheap", "output": 1}]},
        {"models": [{"input": 1, "output": 1}]},
        {"models": 5},
        [],
    ],
)
def test_a_file_that_cannot_be_used_is_left_out_whole_with_a_warning(bad, monkeypatch):
    logger = _Logger()
    monkeypatch.setattr(price_list_loader, "logger", logger)
    prices = PriceListLoader(FakeResources({
        "config/gemini_models.json": bad,
        "config/other_models.json": OTHER,
    })).load()
    assert len(prices) == 1 and "claude-y" in prices and len(logger.calls) == 1


def test_no_files_is_an_empty_list():
    assert len(PriceListLoader(FakeResources()).load()) == 0


def test_the_real_price_files_of_the_repository_load():
    import json
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[5]
    files = {f"config/{name}": json.loads((RESOURCES_VIEW / "config" / name).read_text(encoding="utf-8")) for name in (
        "gemini_models.json",
        "other_models.json",
    )}
    prices = PriceListLoader(FakeResources(files)).load()
    assert len(prices) >= 10
