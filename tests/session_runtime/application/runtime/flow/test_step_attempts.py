"""T-10.8: a step is run again while its answer says retry or error (`Pipeline._run_step` of the old code)."""
import pytest

from session_runtime.application.runtime.flow.step_attempts import StepAttempts
from engine.application.services.settings.agent_settings import AgentSettings
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.runnable_step import RunnableStep
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.default_response.next_step import NextStep
from session_runtime.domain.operations.failure.agent_failure import AgentFailure
from engine.domain.operations.failure.failure_kind import FailureKind
from tests.application.fakes import FakeSettings


def _attempts(max_attempts="3"):
    return StepAttempts(AgentSettings(FakeSettings({"AI_AGENT_MAX_ATTEMPTS": max_attempts})))


def _step(statuses, retry=True):
    runs = []
    script = list(statuses)

    def run(state):
        runs.append(1)
        state.next_step = NextStep.of(script.pop(0))

    return RunnableStep("triage_specialist", run, None, retry, 1), runs


def test_a_step_that_says_proceed_runs_once():
    step, runs = _step(["proceed"])
    _attempts().run(
        step,
        FlowState(message="m"),
    )
    assert len(runs) == 1


@pytest.mark.parametrize("bad", ["retry", "error"])
def test_a_step_that_says_retry_or_error_runs_again_until_it_says_something_else(bad):
    step, runs = _step([bad, bad, "proceed"])
    state = FlowState(message="m")
    _attempts().run(step, state)
    assert len(runs) == 3 and state.next_step.status.value == "proceed"


def test_a_step_that_never_stops_saying_it_is_a_reported_error_of_that_step():
    step, runs = _step(["retry"] * 3)
    with pytest.raises(AgentFailure) as raised:
        _attempts().run(
            step,
            FlowState(message="m"),
        )
    assert len(runs) == 3 and raised.value.kind is FailureKind.REPORTED_ERROR and raised.value.step == "triage_specialist"
    assert "while understanding your request" in raised.value.apology()


def test_a_place_that_does_not_ask_for_retries_accepts_whatever_the_step_says():
    step, runs = _step(["retry"], retry=False)
    _attempts().run(
        step,
        FlowState(message="m"),
    )
    assert len(runs) == 1


def test_the_number_of_runs_is_the_setting():
    step, runs = _step(["retry"] * 5)
    with pytest.raises(AgentFailure):
        _attempts("5").run(
            step,
            FlowState(message="m"),
        )
    assert len(runs) == 5
    step, runs = _step(["retry"])
    with pytest.raises(AgentFailure):
        _attempts("1").run(
            step,
            FlowState(message="m"),
        )
    assert len(runs) == 1


def test_an_error_of_the_step_itself_is_not_caught():
    def boom(state):
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        _attempts().run(
            RunnableStep("s", boom, None, True),
            FlowState(message="m"),
        )
