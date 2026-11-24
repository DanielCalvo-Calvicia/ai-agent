"""`scripts/check_agent.py`: assembles every profile, flow, step and model set; strict; `--explain <profile>` (the `check_agent` cases of `old/tests/test_assemble.py`)."""
import json

from tests.scripts.helpers import copy_of_repository, script

check = script("check_agent")


def _run(*argv):
    lines = []
    root_path = check.ScriptPaths.root()
    if "--root" in argv:
        root_path = argv[argv.index("--root") + 1]
    code = check.CheckAgent(root_path).run(
        list(argv),
        out=lines.append,
    )
    return code, "\n".join(lines)


def test_the_repository_passes_and_says_what_it_found():
    code, text = _run()
    assert code == 0 and text.startswith("ok: 9 profile(s), 6 flow(s), 16 step declaration(s), 11 model set(s), 4 MCP server(s)")


def test_explain_shows_the_steps_models_tools_prompts_hash_and_cost_of_a_profile():
    code, text = _run("--explain", "special")
    assert code == 0
    assert "profile special: flow special, models claude_mixed" in text and "hash " in text and "triage_specialist" in text and "action_executor" in text
    assert "cognitive_worker" in text and "claude-haiku-4-5" in text and "claude-sonnet-5-5" in text and "aws_microservice, dynamics_microservice" in text
    assert "prompts/profiles/tools/project_manager.txt" not in text and "(append)" in text and "cost of one message with a big plan" in text


def test_explain_of_a_profile_that_does_not_exist_names_the_ones_that_do():
    code, text = _run("--explain", "nope")
    assert code == 1 and "no profile 'nope'" in text and "default" in text


def test_explain_without_a_name_is_the_same_error():
    assert _run("--explain")[0] == 1


def test_a_profile_that_names_a_flow_that_does_not_exist_is_a_problem_with_its_file_and_the_exit_code_is_1(tmp_path):
    root = copy_of_repository(tmp_path)
    path = root / "resources" / "profiles" / "chat.json"
    profile_data = json.loads(path.read_text(encoding="utf-8"))
    profile_data["flow"] = "no_such_flow"
    path.write_text(
        json.dumps(profile_data),
        encoding="utf-8",
    )
    code, text = _run(
        "--root",
        str(root),
    )
    assert code == 1 and "error: profiles/chat:" in text and "no_such_flow" in text and "1 problem(s)" in text.splitlines()[-1] + text and "profile(s) are fine" in text


def test_a_file_that_is_not_json_is_a_problem_by_file(tmp_path):
    root = copy_of_repository(tmp_path)
    (root / "resources" / "flows" / "special.json").write_text("{ not json", encoding="utf-8")
    code, text = _run(
        "--root",
        str(root),
    )
    assert code == 1 and "flows/special" in text and "not valid JSON" in text


def test_the_servers_are_the_ones_the_client_can_speak_not_the_ones_whose_url_is_set_today(monkeypatch):
    monkeypatch.delenv("DYNAMICS_MCP_URL", raising=False)
    names = check.CheckAgent.server_names(check.CheckAgent(check.ScriptPaths.root()).assemble())
    assert "dynamics_microservice" in names and "aws_microservice" in names and "fetch" not in names


def test_main_reads_root_from_the_arguments(tmp_path):
    assert check.main(["--root", str(copy_of_repository(tmp_path))]) == 0
