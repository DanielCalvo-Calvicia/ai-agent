"""T-10.4: the `LLM call` line holds names, counts, cost and duration and never a text (constraint 5; the static keys are checked by `test_logging.py`)."""
from session_runtime.application.runtime.metrics.helpers import log_llm_call as log_llm_call_module
from session_runtime.application.runtime.metrics.helpers.log_llm_call import log_llm_call
from engine.domain.base_objects.llm._shared.value_objects.cost import CostUsd
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord


class _Logger:
    calls: list

    def __init__(self):
        self.calls = []

    def info(self, message, **fields):
        self.calls.append((message, fields))


def _record(**changes):
    values = dict(
        request_id="req-1",
        phase_id=2,
        phase_name="project_manager",
        model="m",
        prompt_tokens=10,
        completion_tokens=5,
        total_tokens=15,
        profile="special",
        flow="special",
        client="brain",
        profile_hash="0123456789abcdef" * 4,
        cost_usd=CostUsd(0.25),
        duration_ms=40,
    )
    values.update(changes)
    return RequestRecord(**values)


def test_the_line_has_the_profile_flow_step_model_tokens_cost_and_duration(monkeypatch):
    logger = _Logger()
    monkeypatch.setattr(log_llm_call_module, "logger", logger)
    log_llm_call(_record())
    message, fields = logger.calls[0]
    assert message == "LLM call"
    assert fields == {
        "profile": "special",
        "flow": "special",
        "step": "project_manager",
        "phase_id": 2,
        "model": "m",
        "client": "brain",
        "profile_hash": "0123456789ab",
        "prompt_tokens": 10,
        "completion_tokens": 5,
        "total_tokens": 15,
        "cost_usd": 0.25,
        "duration_ms": 40,
    }


def test_a_call_with_no_price_and_no_timing_logs_none(monkeypatch):
    logger = _Logger()
    monkeypatch.setattr(log_llm_call_module, "logger", logger)
    log_llm_call(_record(cost_usd=None, duration_ms=None, profile_hash=""))
    assert logger.calls[0][1]["cost_usd"] is None and logger.calls[0][1]["duration_ms"] is None and logger.calls[0][1]["profile_hash"] == ""


def test_only_the_first_twelve_characters_of_the_profile_hash_are_logged(monkeypatch):
    logger = _Logger()
    monkeypatch.setattr(log_llm_call_module, "logger", logger)
    log_llm_call(_record())
    assert len(logger.calls[0][1]["profile_hash"]) == 12
