"""T-10.7: an action is ready when everything it needs is settled (`_inputs_of` and `_is_ready` of the old executor)."""
from session_runtime.application.runtime.steps.code.action_executor import inputs_needed_by, is_action_ready
from session_runtime.domain.base_objects.session_objects.flow_run.entities.action_results import ActionResults
from tests.application.engine.steps.code.helpers import action


def test_the_inputs_of_an_action_are_its_subactions_and_its_dependencies():
    parent = action(
        "p",
        dependencies=["d1", "d2"],
        subactions=[action("s1"), action("s2")],
    )
    assert inputs_needed_by(parent) == [
        "s1",
        "s2",
        "d1",
        "d2",
    ] and inputs_needed_by(action("x")) == []


def test_an_action_that_needs_nothing_is_ready():
    assert is_action_ready(
        action("a"),
        {"a"},
        ActionResults(),
    )


def test_an_action_is_ready_when_what_it_needs_worked_or_failed():
    results = ActionResults()
    first, second, dependent = action("a"), action("b"), action("c", dependencies=["a", "b"])
    assert not is_action_ready(dependent, {"a", "b", "c"}, results)
    results.succeed(first, "ok")
    assert not is_action_ready(dependent, {"a", "b", "c"}, results)
    results.fail(second, "no")
    assert is_action_ready(dependent, {"a", "b", "c"}, results)


def test_an_id_nobody_planned_counts_as_settled_so_the_executor_can_fail_the_action_for_it():
    assert is_action_ready(
        action("c", dependencies=["ghost"]),
        {"c"},
        ActionResults(),
    )
