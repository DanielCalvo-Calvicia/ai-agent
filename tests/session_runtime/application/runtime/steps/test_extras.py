"""T-10.6: what a step run once per action is told besides its action (the worker and the operator)."""
import json

from session_runtime.application.runtime.steps.helpers.named_functions import operator_extra
from session_runtime.application.runtime.steps.helpers.named_functions import worker_extra
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from tests.support.steps import full_state, servers


def _told(function, outputs=None, subs=None):
    return json.loads(ModelInputText().of(function(
        full_state(),
        servers(),
        outputs or {},
        subs or {},
    )))


def test_the_worker_is_told_the_goal_and_no_results_when_nothing_is_needed():
    assert _told(worker_extra) == {
        "user_goal": {
            "summary": "the summary",
            "expected_outcome": "the outcome",
            "agent_response": "",
        },
        "dependency_outputs": {},
    }


def test_the_worker_is_told_the_results_of_the_actions_it_needs():
    told = _told(worker_extra, {"a1": "the first result"}, {"s1": "a subaction result"})
    assert told["user_goal"]["summary"] == "the summary" and "the first result" in json.dumps(told) and "a subaction result" in json.dumps(told)


def test_the_operator_is_told_the_servers_the_safety_verdict_and_the_results_it_needs():
    told = _told(operator_extra, {"a1": "earlier result"})
    assert told["available_mcp_servers"] == [{"name": "dynamics_microservice", "tools": []}]
    assert told["safety_and_validation"] == {
        "requires_confirmation": False,
        "sensitive": False,
    } and "earlier result" in json.dumps(told)
