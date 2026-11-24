"""T-10.9: a file with a problem disables what uses it and nothing else (`the flow X cannot be used: ...` of the old assembly)."""
from engine.domain.operations.assembly.dependent_problems import DependentProblems
from engine.domain.base_objects.agent_configuration.value_objects.assembly_report import AssemblyReport
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.profile.profile import Profile
from tests.application.engine.assembly.helpers import real_items


def _objects():
    items = real_items()
    flows = {name: Flow.from_dict(
        item_dictionary,
        name,
    ) for name, item_dictionary in items["flows"].items()}
    profiles = {name: Profile.from_dict(
        item_dictionary,
        name,
    ) for name, item_dictionary in items["profiles"].items()}
    return flows, profiles


def _spread(*problems):
    flows, profiles = _objects()
    report = AssemblyReport()
    for key, message in problems:
        report = report.with_problem(
            ProblemKey.of(key),
            message,
        )
    return DependentProblems().spread(report, flows, profiles)


def _disabled(report):
    return sorted(key.name for key in report.problems if key.is_profile)


def test_a_report_with_no_problem_stays_empty():
    assert not _spread().has_problems


def test_a_step_with_a_problem_disables_the_flows_that_list_it_and_the_profiles_that_run_them():
    report = _spread(("step_defs/draft_writer", "prompt.file: missing"))
    flows_hit = sorted(key.name for key in report.problems if key.kind.value == "flows")
    assert flows_hit == ["conversation", "special"]
    assert report.problems_of(ProblemKey.of("flows/special")) == ("the step 'draft_writer' cannot be used: prompt.file: missing",)
    assert _disabled(report) == ["chat", "default", "dynamics", "special"]
    assert report.problems_of(ProblemKey.of("profiles/special")) == ("the flow 'special' cannot be used: the step 'draft_writer' cannot be used: prompt.file: missing",)


def test_a_flow_with_a_problem_disables_only_the_profiles_that_run_it():
    report = _spread(("flows/movement", "no result_from"))
    assert _disabled(report) == ["movement"] and report.problems_of(ProblemKey.of("profiles/movement")) == ("the flow 'movement' cannot be used: no result_from",)


def test_a_model_set_with_a_problem_disables_the_profiles_that_name_it_in_any_level():
    report = _spread(("model_sets/claude_mixed", "a model that does not exist"))
    assert _disabled(report) == [
        "dynamics",
        "special",
    ] and "the model set 'claude_mixed' cannot be used" in report.problems_of(ProblemKey.of("profiles/dynamics"))[0]


def test_a_file_that_nobody_uses_disables_nothing_and_a_profile_problem_stays_its_own():
    assert _disabled(_spread(("model_sets/balanced", "x"))) == []
    report = _spread(("profiles/chat", "its own problem"))
    assert _disabled(report) == ["chat"] and report.problems_of(ProblemKey.of("profiles/chat")) == ("its own problem",)


def test_a_profile_with_its_own_steps_is_disabled_by_a_step_it_lists():
    flows, profiles = _objects()
    profiles["mine"] = Profile.from_dict(
        {
            "steps": ["draft_writer", "editor_in_chief"],
            "models": "proven",
            "token_sha256": "a" * 64,
        },
        "mine",
    )
    report = DependentProblems().spread(
        AssemblyReport().with_problem(
            ProblemKey.of("step_defs/editor_in_chief"),
            "broken",
        ),
        flows,
        profiles,
    )
    assert "mine" in _disabled(report) and "the step 'editor_in_chief' cannot be used: broken" in report.problems_of(ProblemKey.of("profiles/mine"))[0]
