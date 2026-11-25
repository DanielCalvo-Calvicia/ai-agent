"""T-10.7: the operator asked again while it gives nothing (the cases of `old/tests/test_mcp_step_retry.py`)."""
from engine.application.dtos.outbound.tools import ToolCallRecord
from session_runtime.application.runtime.steps.code.action_asker import ActionAsker
from session_runtime.application.runtime.steps.code.operator_attempts import OperatorAttempts
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from tests.application.fakes import FakeSettings, ScriptedLLM, model_over
from tests.application.engine.steps.code.helpers import STEPS, Parts, answer_for, tool_action


class _ToolUsingLLM(ScriptedLLM):
    """A model that calls tools while it answers, as the SDK does inside `ask`: the adapter reports each call (and a final failure) into the activity."""

    _activity: object
    _calls: list
    _final_on: set
    asked: int

    def __init__(self, activity, *script, calls=(), final_on=()):
        super().__init__(*script)
        self._activity = activity
        self._calls = list(calls)
        self._final_on = set(final_on)
        self.asked = 0

    def ask(self, request, tools=None):
        self.asked += 1
        if self._calls:
            self._activity.report_call(self._calls.pop(0))
        if self.asked in self._final_on:
            self._activity.report_final_failure()
        return super().ask(request, tools)


def _attempts(parts, attempts="3"):
    parts.settings.set("AI_AGENT_MAX_ATTEMPTS", attempts)
    return OperatorAttempts(
        ActionAsker(
            parts.caller,
            ModelInputText(),
        ),
        STEPS["mcp_operator"],
        parts.activity,
        parts.metrics,
        parts.context.settings,
    )


def _parts(*script, calls=(), final_on=()):
    parts = Parts()
    llm = _ToolUsingLLM(parts.activity, *script, calls=calls, final_on=final_on)
    parts.llm = llm
    parts.chain.retrying._model = model_over(llm)
    parts.chain.model_caller._fallback._model = model_over(llm)
    return parts


def _call(name="customer_orders"):
    return ToolCallRecord.of(name, "ok", 5)


def test_an_answer_with_an_output_ends_it_at_the_first_try():
    parts = _parts(answer_for(output="the result"))
    assert _attempts(parts).run(
        tool_action(),
        {},
        [],
        None,
    ) == (
        "the result",
        "",
    ) and parts.llm.asked == 1


def test_an_empty_answer_is_asked_again_until_the_attempts_are_spent():
    parts = _parts(
        answer_for(),
        answer_for(),
        answer_for(),
    )
    assert _attempts(parts).run(
        tool_action(),
        {},
        [],
        None,
    ) == ("", "") and parts.llm.asked == 3


def test_the_error_of_the_last_try_comes_back():
    parts = _parts(
        answer_for(error="first"),
        answer_for(error="second"),
    )
    assert _attempts(parts, "2").run(
        tool_action(),
        {},
        [],
        None,
    ) == ("", "second")


def test_a_failure_that_asking_again_cannot_fix_stops_the_loop():
    parts = _parts(
        answer_for(error="the tool timed out"),
        answer_for(output="never asked"),
        final_on=[1],
    )
    assert _attempts(parts).run(
        tool_action(),
        {},
        [],
        None,
    ) == (
        "",
        "the tool timed out",
    ) and parts.llm.asked == 1


def test_the_tool_calls_of_every_try_are_recorded_in_the_metrics_even_when_the_try_gives_nothing():
    parts = _parts(
        answer_for(),
        answer_for(output="ok"),
        calls=[_call("first"), _call("second")],
    )
    _attempts(parts).run(
        tool_action(),
        {},
        [],
        None,
    )
    assert [tool_call.tool for tool_call in parts.metrics.tool_calls] == ["first", "second"]


def test_the_tool_calls_are_recorded_even_when_the_try_raises():
    parts = _parts(
        RuntimeError("model down"),
        calls=[_call("made before it failed")],
    )
    try:
        _attempts(parts, "1").run(
            tool_action(),
            {},
            [],
            None,
        )
    except Exception:
        pass
    assert [tool_call.tool for tool_call in parts.metrics.tool_calls] == ["made before it failed"]


def test_one_attempt_means_no_second_try():
    parts = _parts(
        answer_for(),
        answer_for(output="never"),
    )
    assert _attempts(
        parts,
        "1",
    ).run(
        tool_action(),
        {},
        [],
        None,
    ) == (
        "",
        "",
    ) and parts.llm.asked == 1
