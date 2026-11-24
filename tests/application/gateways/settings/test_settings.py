"""T-10.3: the readers of variables: the defaults, the bad values, and that they read on every call. Ported from the cases of `old/tests/test_failures.py`
(`TestSetting`), `test_mcp_call_cap.py` and `test_expression.py` (the settings)."""
import pytest

from engine.application.services.settings.agent_settings import AgentSettings
from tests.application.fakes import FakeSettings


class TestRetrySettings:
    def test_the_defaults(self):
        retry = AgentSettings(FakeSettings())
        assert retry.max_attempts() == 3 and retry.retry_wait_seconds() == 1.0

    @pytest.mark.parametrize(
        "setting_text, expected",
        [("5", 5), ("1", 1), ("0", 1), ("-4", 1), ("two", 3), ("", 3), ("2.5", 3)],
    )
    def test_the_attempts_are_one_or_more_and_a_bad_value_is_the_default(self, setting_text, expected):
        assert AgentSettings(FakeSettings({"AI_AGENT_MAX_ATTEMPTS": setting_text})).max_attempts() == expected

    @pytest.mark.parametrize(
        "setting_text, expected",
        [("0", 0.0), ("2.5", 2.5), ("-1", 0.0), ("soon", 1.0)],
    )
    def test_the_wait_is_zero_or_more_and_a_bad_value_is_the_default(self, setting_text, expected):
        assert AgentSettings(FakeSettings({"AI_AGENT_RETRY_WAIT_SECONDS": setting_text})).retry_wait_seconds() == expected

    def test_a_change_while_the_service_runs_is_seen(self):
        settings = FakeSettings()
        retry = AgentSettings(settings)
        assert retry.max_attempts() == 3
        settings.set("AI_AGENT_MAX_ATTEMPTS", "7")
        assert retry.max_attempts() == 7


class TestToolSettings:
    def test_the_defaults(self):
        tools = AgentSettings(FakeSettings())
        assert tools.max_mcp_calls() == 5 and tools.parallel_actions() == 1

    @pytest.mark.parametrize(
        "setting_text, expected",
        [("0", 0), ("3", 3), (" 8 ", 8), ("", 5), ("   ", 5)],
    )
    def test_the_cap_of_mcp_calls(self, setting_text, expected):
        assert AgentSettings(FakeSettings({"AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE": setting_text})).max_mcp_calls() == expected

    @pytest.mark.parametrize("setting_text", ["-1", "many", "2.5"])
    def test_a_bad_cap_is_the_default_and_never_zero(self, setting_text):
        assert AgentSettings(FakeSettings({"AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE": setting_text})).max_mcp_calls() == 5

    def test_the_number_a_profile_sets_wins_over_the_variable_even_when_zero(self):
        tools = AgentSettings(FakeSettings({"AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE": "9"}))
        assert tools.max_mcp_calls(2) == 2 and tools.max_mcp_calls(0) == 0 and tools.max_mcp_calls(None) == 9

    @pytest.mark.parametrize(
        "setting_text, expected",
        [("4", 4), ("1", 1), ("0", 1), ("-2", 1), ("x", 1), ("", 1)],
    )
    def test_the_parallel_actions_are_one_or_more(self, setting_text, expected):
        assert AgentSettings(FakeSettings({"AI_AGENT_PARALLEL_ACTIONS": setting_text})).parallel_actions() == expected


class TestHistorySettings:
    def test_the_default_is_six_requests(self):
        assert AgentSettings(FakeSettings()).history_limit().turns == 6

    @pytest.mark.parametrize(
        "setting_text, expected",
        [("0", 0), ("10", 10), (" 3 ", 3), ("", 6), ("-1", 6), ("lots", 6), ("2.5", 6)],
    )
    def test_the_variable_and_its_bad_values(self, setting_text, expected):
        assert AgentSettings(FakeSettings({"AI_AGENT_HISTORY_TURNS": setting_text})).history_limit().turns == expected

    def test_the_number_a_profile_sets_wins_over_the_variable_even_when_zero(self):
        history = AgentSettings(FakeSettings({"AI_AGENT_HISTORY_TURNS": "9"}))
        assert history.history_limit(2).turns == 2 and history.history_limit(0).turns == 0 and history.history_limit(None).turns == 9


class TestSpeechSettings:
    def test_the_defaults(self):
        speech = AgentSettings(FakeSettings())
        assert speech.speech_rate().chars_per_second == 14.0 and speech.gesture_seed() is None

    @pytest.mark.parametrize(
        "setting_text, expected",
        [
            ("20", 20.0),
            ("7.5", 7.5),
            ("0", 14.0),
            ("-3", 14.0),
            ("fast", 14.0),
            ("", 14.0),
            ("inf", 14.0),
            ("nan", 14.0),
        ],
    )
    def test_the_rate_must_be_a_number_above_zero_or_it_is_the_default(self, setting_text, expected):
        assert AgentSettings(FakeSettings({"AI_AGENT_SPEECH_CHARS_PER_SECOND": setting_text})).speech_rate().chars_per_second == expected

    @pytest.mark.parametrize(
        "setting_text, expected",
        [("42", 42), ("0", 0), ("-5", -5), ("", None), ("seed", None), ("1.5", None)],
    )
    def test_the_seed_is_a_whole_number_or_none(self, setting_text, expected):
        assert AgentSettings(FakeSettings({"AI_AGENT_EXPRESSION_SEED": setting_text})).gesture_seed() == expected

    def test_the_rate_sizes_a_gesture_from_the_length_of_the_reply(self):
        speech = AgentSettings(FakeSettings({"AI_AGENT_SPEECH_CHARS_PER_SECOND": "10"}))
        assert speech.speech_rate().seconds_for("  " + "a" * 50 + "  ") == 5.0
