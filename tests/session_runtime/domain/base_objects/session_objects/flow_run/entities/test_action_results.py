"""T-10.7: what the actions of a run have settled so far (`_succeed` and `_fail` of the old executor)."""
from session_runtime.domain.base_objects.session_objects.flow_run.entities.action_results import ActionResults
from tests.application.engine.steps.code.helpers import action


def test_a_success_keeps_the_output_on_the_action_and_for_the_others():
    results, an_action = ActionResults(), action("a1")
    results.succeed(an_action, "the result")
    assert an_action.output.value == "the result" and results.outputs == {"a1": "the result"} and results.settled("a1") and an_action.is_successful()


def test_a_failure_marks_the_action_and_keeps_the_reason():
    results, an_action = ActionResults(), action("a1")
    results.fail(an_action, "it did not work")
    assert an_action.error.value == "it did not work" and results.failures == {"a1": "it did not work"} and results.settled("a1") and an_action.is_failed()


def test_an_action_nobody_settled_is_not_settled():
    assert ActionResults().settled("a1") is False


def test_an_action_that_already_carries_an_error_from_the_plan_keeps_the_result_anyway():
    an_action = action("a1")
    an_action.mark_failed("the plan said it would fail")
    ActionResults().succeed(an_action, "but it worked")
    assert an_action.output.value == "but it worked"
