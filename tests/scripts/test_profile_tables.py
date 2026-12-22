"""The tables of a profile, built on the assembled objects (the old `profile_tables.py` rebuilt in T-10.15)."""
import pytest

from scripts.tables.profile_tables import DOC_PATH, ProfileTables, money
from tests.scripts.helpers import script
from tests.support.flat_resources import FLAT_ROOT

check = script("check_agent")
ASSEMBLY = check.CheckAgent(str(FLAT_ROOT)).assemble()
TABLES = ProfileTables(
    ASSEMBLY,
    check.CheckAgent.server_names(ASSEMBLY),
)


def test_every_profile_is_explained_and_the_hash_is_the_one_of_the_assembly():
    assert TABLES.names == sorted(ASSEMBLY.configuration.profiles) and len(TABLES.names) == 9
    for name in TABLES.names:
        report = TABLES.explain(name)
        assert report["hash"] == ASSEMBLY.hashes.hash_of(name) and len(report["hash"]) == 64 and report["rows"]


def test_the_steps_of_special_are_the_flow_with_the_per_action_steps_after_the_executor():
    rows = TABLES.explain("special")["rows"]
    step_flags = []
    for row in rows:
        step_flags.append((
            row["step"],
            row["by_executor"],
        ))
    assert step_flags == [
        ("triage_specialist", False),
        ("project_manager", False),
        ("safety_quality_gatekeeper", False),
        ("action_executor", False),
        ("cognitive_worker", True),
        ("mcp_operator", True),
        ("data_engineer", True),
        ("draft_writer", False),
        ("editor_in_chief", False),
    ]


def test_a_code_step_has_no_model_and_an_llm_step_has_a_list_whose_first_answers():
    rows = {row["step"]: row for row in TABLES.explain("special")["rows"]}
    assert rows["action_executor"]["models"] == [] and rows["action_executor"]["kind"] == "code"
    assert rows["project_manager"]["models"] == ["claude-sonnet-5-5"] and rows["project_manager"]["source"] == "models (set claude_mixed)"
    assert len(TABLES.explain("default")["rows"][0]["models"]) == 3          # `proven`: one model and two fallbacks


def test_the_tools_column_is_for_the_planner_and_the_operator_only_and_default_has_none():
    special = {row["step"]: row["tools"] for row in TABLES.explain("special")["rows"]}
    assert special["project_manager"] == [
        "dynamics_microservice",
    ] and special["mcp_operator"] == [
        "dynamics_microservice",
    ] and special["draft_writer"] is None
    assert {row["step"]: row["tools"] for row in TABLES.explain("dynamics")["rows"]}["project_manager"] == ["dynamics_microservice"]
    assert {row["step"]: row["tools"] for row in TABLES.explain("default")["rows"]}["project_manager"] == []


def test_without_servers_there_is_no_tools_column():
    assert all(row["tools"] is None for row in ProfileTables(ASSEMBLY).explain("special")["rows"])


def test_the_prompt_changes_of_a_profile_are_named():
    rows = {row["step"]: row["prompt_override"] for row in TABLES.explain("special")["rows"]}
    assert rows["draft_writer"] == "append" and rows["project_manager"] == "append" and rows["triage_specialist"] == ""
    assert {row["step"]: row["prompt_override"] for row in TABLES.explain("chat")["rows"]}["draft_writer"] == ""


def test_the_cost_is_an_estimate_with_a_total_and_the_movement_profile_is_partial():
    special = TABLES.explain("special")
    assert special["visible"] > 0 and special["thinking"] >= special["visible"]
    assert TABLES.explain("movement")["partial"] is True and TABLES.explain("movement")["visible"] == 0


def test_the_text_has_a_header_a_row_per_step_and_the_cost():
    text = ProfileTables.text(TABLES.explain("chat"))
    assert text.startswith("profile chat: flow conversation") and "draft_writer" in text and "answers with text" in text and "cost of one message" in text


@pytest.mark.parametrize(
    "amount, shown",
    [(None, "-"), (0, "$0"), (0.00123, "$0.0012"), (0.5, "$0.500"), (12.345, "$12.35")],
)
def test_money(amount, shown):
    assert money(amount) == shown


def test_the_document_is_up_to_date():
    assert open(
        DOC_PATH,
        encoding="utf-8",
    ).read().replace(
        "\row\n",
        "\n",
    ) == script("model_tables").load_tables().markdown(), "run: windows\\Scripts\\python.exe scripts\\model_tables.py --profiles"


def test_the_document_has_one_section_per_profile_and_says_it_is_generated():
    text = TABLES.markdown()
    assert all(f"## `{name}`" in text for name in TABLES.names) and "Do not edit by hand" in text and text.endswith("\n")
