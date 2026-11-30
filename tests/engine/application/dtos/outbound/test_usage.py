"""T-09.3: the usage of an LLM call (base_objects/llm/_shared: TokenCount, CallDetails, CostUsd, RequestRecord, TokensUsage)."""
import dataclasses
import json

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.value_objects.tokens_usage import TokensUsage
from engine.domain.base_objects.llm._shared.value_objects.call_details import CallDetails
from engine.domain.base_objects.llm._shared.value_objects.cost import CostUsd
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord
from engine.domain.base_objects.llm._shared.value_objects.token_count import TokenCount


class TestTokenCount:
    def test_it_starts_at_zero(self):
        assert TokenCount().to_dict() == {"prompt": 0, "completion": 0, "total": 0, "requests": 0}

    def test_each_call_adds_its_tokens_and_counts_one_request(self):
        count = TokenCount()
        count.add(10, 5, 15)
        count.add(1, 2, 3)
        assert count.to_dict() == {"prompt": 11, "completion": 7, "total": 18, "requests": 2}

    def test_two_counts_do_not_share_their_numbers(self):
        first_count = TokenCount()
        second_count = TokenCount()
        first_count.add(1, 1, 2)
        assert second_count.requests == 0


class TestCallDetails:
    def test_an_empty_one_has_no_text_and_no_time(self):
        details = CallDetails()
        assert details.message == "" and details.input_text is None and details.output_text is None
        assert details.started_ns is None and details.ended_ns is None
        assert details.profile == details.flow == details.client == details.profile_hash == ""

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            CallDetails().message = "x"


class TestCostUsd:
    @pytest.mark.parametrize("amount", [0, 0.0, 0.0012, 3, 12345.678])
    def test_a_finite_amount_of_zero_or_more_is_accepted(self, amount):
        assert float(CostUsd(amount)) == float(amount)

    @pytest.mark.parametrize(
        "amount",
        [-0.0001, -1, float("nan"), float("inf"), float("-inf")],
    )
    def test_a_negative_or_not_finite_amount_is_refused(self, amount):
        with pytest.raises(InvalidValue):
            CostUsd(amount)

    @pytest.mark.parametrize("amount", ["1.5", None, True, [1]])
    def test_something_that_is_not_a_number_is_refused(self, amount):
        with pytest.raises(InvalidValue, match="number"):
            CostUsd(amount)


def _record(**changes):
    values = dict(
        request_id="r1",
        phase_id=1,
        phase_name="triage_specialist",
        model="gemini-3.1-flash-lite",
        prompt_tokens=100,
        completion_tokens=20,
        total_tokens=120,
    )
    values.update(changes)
    return RequestRecord(**values)


class TestRequestRecord:
    def test_the_dictionary_has_the_keys_the_reports_read(self):
        assert set(_record().to_dict()) == {
            "request_id",
            "phase_id",
            "phase_name",
            "model",
            "prompt_tokens",
            "completion_tokens",
            "total_tokens",
            "action_id",
            "profile",
            "flow",
            "step",
            "client",
            "profile_hash",
            "cost_usd",
        }

    def test_the_step_is_the_phase_name(self):
        assert _record(phase_name="draft_writer").to_dict()["step"] == "draft_writer"

    def test_a_model_without_a_price_has_no_cost_and_a_priced_one_gives_a_number(self):
        assert _record().to_dict()["cost_usd"] is None
        cost = _record(cost_usd=CostUsd(0.0042)).to_dict()["cost_usd"]
        assert cost == 0.0042 and isinstance(cost, float)

    def test_the_duration_is_kept_but_never_in_the_dictionary(self):
        record = _record(duration_ms=1234)
        assert record.duration_ms == 1234 and "duration_ms" not in record.to_dict()

    def test_the_run_fields_are_empty_by_default(self):
        record_dictionary = _record().to_dict()
        assert record_dictionary["profile"] == record_dictionary["flow"] == record_dictionary["client"]
        assert record_dictionary["profile_hash"] == "" and record_dictionary["action_id"] is None

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            _record().model = "other"

    def test_the_dictionary_is_json(self):
        assert json.loads(json.dumps(_record(cost_usd=CostUsd(0.5)).to_dict()))["cost_usd"] == 0.5


class TestTokensUsage:
    def test_whole_numbers_of_zero_or_more_are_accepted(self):
        usage = TokensUsage(10, 5, 15)
        assert (usage.prompt_tokens, usage.completion_tokens, usage.total_tokens) == (10, 5, 15)
        assert TokensUsage(0, 0, 0).total_tokens == 0

    @pytest.mark.parametrize(
        "args",
        [(-1, 0, 0), (0, -1, 0), (0, 0, -1), (1.5, 0, 0), ("1", 0, 0), (None, 0, 0), (True, 0, 0)],
    )
    def test_a_negative_or_not_whole_number_is_refused(self, args):
        with pytest.raises(InvalidValue):
            TokensUsage(*args)

    def test_the_message_names_the_field(self):
        with pytest.raises(InvalidValue, match="completion_tokens"):
            TokensUsage(1, -5, 1)

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            TokensUsage(1, 1, 2).total_tokens = 5
