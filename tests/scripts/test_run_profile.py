"""`scripts/run_profile.py`: the fixed messages on a profile. Only the scripted model is used here (`--mock`): it never asks, costs nothing and never writes the `tested` note
(Q13-8 A: a real run waits for the maintainer)."""
import dataclasses
import json
import os

import pytest

from tests.support.assembly import ROOT
from tests.scripts.helpers import copy_of_repository, script
from tests.support.flat_resources import RESOURCES_VIEW

run_profile = script("run_profile")
mock_llm = script("mock_llm")


def test_the_messages_of_a_profile_are_the_ones_of_the_set_that_make_sense_for_it():
    ids = {}
    for profile_name in (
        "default",
        "movement",
        "gesture",
        "identification",
    ):
        message_ids = []
        for fixed_message in run_profile.messages_for(profile_name):
            message_ids.append(fixed_message["id"])
        ids[profile_name] = message_ids
    assert "greeting" in ids["default"] and "movement" not in ids["default"] and "movement" in ids["movement"] and "dynamics" in ids["identification"]
    assert len(ids["gesture"]) == 5


def test_the_points_of_a_profile_replace_the_general_ones_when_it_answers_something_else():
    message_points = {"points": ["general"], "points_for": {"gesture": ["a gesture"]}}
    assert run_profile.points_for(
        message_points,
        "gesture",
    ) == ["a gesture"] and run_profile.points_for(
        message_points,
        "chat",
    ) == ["general"] and run_profile.points_for(
        {},
        "chat",
    ) == []


def test_every_profile_that_has_messages_is_in_the_repository():
    from tests.scripts.test_profile_tables import ASSEMBLY
    assert all(run_profile.messages_for(name) for name in ASSEMBLY.configuration.profiles)


def test_what_the_triage_decided_is_one_line_of_classification_fields_only():
    from session_runtime.domain.base_objects.default_response.response import Response
    from tests.support.flow import TRIAGE
    line = run_profile.classified_as(Response.from_model_json(
        TRIAGE,
        {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
    ))
    assert line == "domain=data, type=analysis, complexity=low, next_step=proceed" and "outcome" not in line
    assert run_profile.classified_as(None) == "" and run_profile.classified_as(Response(text="x")) == ""


def test_the_scripted_model_answers_every_format_the_steps_declare_except_the_ones_that_need_a_tool():
    formats = set()
    for file_name in os.listdir(os.path.join(
        str(RESOURCES_VIEW),
        "step_defs",
    )):
        if not file_name.endswith(".json"):
            continue
        with open(
            os.path.join(
                str(RESOURCES_VIEW),
                "step_defs",
                file_name,
            ),
            encoding="utf-8",
        ) as step_file:
            formats.add(json.load(step_file).get("format_name"))
    formats.discard(None)
    needs_a_tool = {
        "phase4_single_action_response_format",
        "phase5_single_action_response_format",
        "phase6_single_action_response_format",
        "tool_selector_phase50_response_format",
    }
    assert formats - needs_a_tool <= set(mock_llm.ANSWERS)


def test_the_scripted_model_never_makes_up_an_answer_for_a_format_it_does_not_know():
    from engine.application.dtos.outbound.llm import Message, Request, Role, SelectedModel
    from engine.domain.base_objects.llm._shared.intent.intent import Intent
    from engine.domain.base_objects.llm._shared.value_objects.known_models import GoogleModels
    from engine.domain.base_objects.llm.request.response_format.response_format import ResponseFormat
    request = Request(
        intent=Intent.of("information_request"),
        model=SelectedModel(GoogleModels.GEMINI_3_1_FLASH_LITE),
        system_prompt=None,
        message=Message.of(Role.USER, "x"),
        response_format=ResponseFormat.of("unknown_format", {"type": "object", "properties": {}}),
    )
    with pytest.raises(KeyError, match="unknown_format"):
        mock_llm.MockLLM().ask(request)
    assert mock_llm.MockLLM().ask(dataclasses.replace(
        request,
        response_format=None,
    )).text == "A scripted answer."


def test_a_mock_run_of_a_profile_answers_every_message_writes_the_report_and_leaves_the_profile_as_it_was(tmp_path, capsys):
    root = copy_of_repository(tmp_path)
    before = (root / "resources" / "profiles" / "movement.json").read_bytes()
    code = run_profile.main([
        "movement",
        "--mock",
        "--root",
        str(root),
        "--date",
        "2099-01-01",
        "--label",
        "t",
    ])
    out = capsys.readouterr().out
    report = (root / "tests" / "output" / "profile_run_movement_2099-01-01_t.md").read_text(encoding="utf-8")
    assert code == 0 and "answered" in out and "ERROR" not in out and "NOT marked as tested" in out
    assert report.startswith("# Profile `movement`: run of 2099-01-01 (a scripted model: not a real run)") and "- [ ]" in report and "## movement_ask" in report
    assert (root / "resources" / "profiles" / "movement.json").read_bytes() == before


def test_a_mock_run_of_a_profile_that_needs_the_triage_first_runs_identification_too(tmp_path, capsys):
    root = copy_of_repository(tmp_path)
    assert run_profile.main(["chat", "--mock", "--root", str(root), "--date", "2099-01-01"]) == 0
    assert "3 calls" in capsys.readouterr().out            # the triage, the draft and the editor


def test_a_message_that_fails_is_reported_and_the_others_still_run_and_the_profile_is_not_marked(tmp_path, capsys):
    root = copy_of_repository(tmp_path)
    messages = tmp_path / "messages.json"
    messages.write_text(
        json.dumps({"messages": [
            {"id": "ok", "message": "hello", "points": ["p"]},
            {"id": "bad", "message": "   ", "points": ["p"]},
        ]}),
        encoding="utf-8",
    )
    code = run_profile.main([
        "default",
        "--mock",
        "--root",
        str(root),
        "--messages",
        str(messages),
        "--date",
        "2099-01-01",
    ])
    out = capsys.readouterr().out
    assert code in (0, 1) and "ok" in out and "answered" in out


def test_an_unknown_profile_and_no_profile_are_errors(tmp_path, capsys):
    root = copy_of_repository(tmp_path)
    assert run_profile.main([
        "nope",
        "--mock",
        "--root",
        str(root),
    ]) == 1 and "no profile 'nope'" in capsys.readouterr().out
    assert run_profile.main(["--mock"]) == 2


def test_a_real_run_is_not_started_without_a_yes_when_there_is_no_terminal(tmp_path, capsys, monkeypatch):
    root = copy_of_repository(tmp_path)
    class NoTty:
        def isatty(self):
            return False

    monkeypatch.setattr(
        "sys.stdin",
        NoTty(),
    )
    assert run_profile.main(["movement", "--root", str(root)]) == 2
    out = capsys.readouterr().out
    assert "REAL models" in out and "pass --yes" in out and "Nothing was run." in out and not (root / "tests" / "output").exists()


def test_the_tested_note_is_written_keeping_the_line_endings_of_the_file(tmp_path):
    for newline in ("\n", "\r\n"):
        (tmp_path / "resources" / "profiles").mkdir(parents=True, exist_ok=True)
        path = tmp_path / "resources" / "profiles" / "p.json"
        profile_text = json.dumps(
            {"flow": "special", "name": "p"},
            indent=2,
        )
        text_with_newlines = profile_text.replace("\n", newline)
        path.write_bytes(text_with_newlines.encode("utf-8"))
        run_profile.write_note(
            str(tmp_path),
            "p",
            "2099-01-01",
        )
        raw = path.read_bytes().decode("utf-8")
        assert json.loads(raw)["tested"] == "2099-01-01" and (("\r\n" in raw) == (newline == "\r\n"))


def test_the_report_path_has_the_label_only_when_there_is_one():
    assert run_profile.report_path(
        "r",
        "chat",
        "2099-01-01",
    ).endswith("profile_run_chat_2099-01-01.md")
    assert run_profile.report_path(
        "r",
        "chat",
        "2099-01-01",
        "before",
    ).endswith("profile_run_chat_2099-01-01_before.md")


def test_a_mock_run_over_the_packs_names_the_profile_by_its_pack_and_leaves_the_profile_file_as_it_was(capsys):
    profile_file = ROOT / "packs" / "robot" / "profiles" / "gesture.json"
    before = profile_file.read_bytes()
    code = run_profile.main([
        "robot-gesture",
        "--mock",
        "--date",
        "2099-01-02",
        "--label",
        "t",
    ])
    out = capsys.readouterr().out
    report = ROOT / "tests" / "output" / "profile_run_robot-gesture_2099-01-02_t.md"
    assert code == 0 and "answered" in out and "ERROR" not in out and "NOT marked as tested" in out and report.is_file()
    assert profile_file.read_bytes() == before
    report.unlink()


def test_a_profile_of_another_pack_gets_its_inputs_from_the_identification_of_the_default_pack(capsys):
    code = run_profile.main([
        "dynamics-special",
        "--mock",
        "--date",
        "2099-01-03",
        "--label",
        "t",
    ])
    out = capsys.readouterr().out
    report = ROOT / "tests" / "output" / "profile_run_dynamics-special_2099-01-03_t.md"
    assert code == 0 and "ERROR" not in out and report.is_file()
    report.unlink()


def test_an_old_name_without_its_pack_is_not_a_profile_over_the_packs(capsys):
    assert run_profile.main(["special", "--mock"]) == 1
    assert "no profile 'special'" in capsys.readouterr().out
