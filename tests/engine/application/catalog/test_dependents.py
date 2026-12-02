"""T-13.7: which definitions use another one, from the declarations of the real configuration (the chain the web page offers when it creates a tagged version)."""
from engine.application.catalog.helpers.dependents_of import dependents_of
from tests.support.assembly import assembler

CONFIGURATION = assembler().assemble().configuration


def _flows_that_list(step_name):
    expected = []
    for flow_name in sorted(CONFIGURATION.flows):
        for reference in CONFIGURATION.flows[flow_name].steps:
            if reference.step.value == step_name:
                expected.append(f"flow/{flow_name}")
    return expected


def _flows_among(names):
    flows = []
    for name in names:
        if name.startswith("flow/"):
            flows.append(name)
    return flows


def test_a_prompt_file_is_used_by_the_steps_that_name_it():
    triage = CONFIGURATION.steps["triage_specialist"]
    assert dependents_of(CONFIGURATION, "prompt", triage.prompt.file) == ["step/triage_specialist"]
    assert dependents_of(CONFIGURATION, "prompt", "prompts/nothing.txt") == []


def test_a_step_is_used_by_exactly_the_flows_that_list_it():
    for step_name in CONFIGURATION.steps:
        assert _flows_among(dependents_of(
            CONFIGURATION,
            "step",
            step_name,
        )) == _flows_that_list(step_name), step_name


def test_a_step_listed_by_the_own_steps_of_a_profile_is_used_by_that_profile_too():
    checked = 0
    for profile_name, profile in CONFIGURATION.profiles.items():
        if profile.flow is not None:
            continue
        for reference in profile.own_flow.steps:
            assert f"profile/{profile_name}" in dependents_of(
                CONFIGURATION,
                "step",
                reference.step.value,
            ), (
                profile_name,
                reference.step.value,
            )
            checked += 1
    assert checked > 0


def test_a_flow_is_used_by_the_profiles_that_run_it():
    assert dependents_of(CONFIGURATION, "flow", "conversation") == ["profile/chat"]
    special = dependents_of(CONFIGURATION, "flow", "special")
    assert "profile/default" in special and "profile/special" in special and special == sorted(special)


def test_a_model_set_is_used_by_the_profiles_that_name_it():
    proven = dependents_of(CONFIGURATION, "model_set", "proven")
    assert "profile/default" in proven and "profile/identification" in proven and "profile/movement" in proven
    assert "profile/special" in dependents_of(CONFIGURATION, "model_set", "claude_mixed")
    assert dependents_of(CONFIGURATION, "model_set", "no_such_set") == []


def test_an_mcp_server_is_used_by_the_profiles_and_flows_whose_tools_name_it():
    used = dependents_of(CONFIGURATION, "mcp_server", "dynamics_microservice")
    assert "profile/dynamics" in used and used == sorted(used) and "profile/chat" not in used


def test_what_nothing_depends_on_has_no_dependents():
    assert dependents_of(CONFIGURATION, "profile", "chat") == []
    assert dependents_of(CONFIGURATION, "state_fields", "state_fields") == []
    assert dependents_of(CONFIGURATION, "price_list", "gemini_models") == []
    assert dependents_of(CONFIGURATION, "cheese", "x") == []
