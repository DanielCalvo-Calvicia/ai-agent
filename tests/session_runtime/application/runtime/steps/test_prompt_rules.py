"""What the prompts and the capabilities text SAY (T-10.16: the cases of the old `test_router.py`, `test_prompt_overrides.py` and `test_expression.py` that stated a rule of a prompt: the golden file
pins the hash of every system prompt, but it does not say what each rule is, so an edit that regenerates it would pass without these)."""
import json
import re

from session_runtime.domain.base_objects.session_objects.movement.value_objects.emotion import Emotion
from tests.support.assembly import ROOT
from tests.support.flat_resources import RESOURCES_VIEW


def _read(*parts):
    return (RESOURCES_VIEW.joinpath(*parts)).read_text(encoding="utf-8")


def _prompt(prefix):
    return next(path for path in sorted((RESOURCES_VIEW / "prompts").glob(f"{prefix}_*.txt"))).read_text(encoding="utf-8")


def test_the_text_flows_have_no_movement_left_in_their_actions_or_prompts():
    schema = json.loads(_read("schema", "response", "general", "actions", "actions.schema.json"))
    assert "robot_action" not in json.dumps(schema)
    assert "robot_action" not in _prompt("2") and "robot_action" not in _prompt("4") and "robot_context" not in _prompt("7")
    assert re.search(
        r"never plan a movement",
        _prompt("2"),
        re.IGNORECASE,
    )


def test_the_capabilities_text_says_the_robot_can_only_read_business_central_and_names_no_tool_or_host():
    text = _read("prompts", "capabilities.txt")
    assert re.search(r"read", text, re.IGNORECASE) and "Business Central" in text
    assert not re.search(
        r"https?://|localhost|\.snowfactory",
        text,
    ) and not re.search(
        r"customer_orders|order_status|customer_card|shipment_",
        text,
    )
    assert re.search(
        r"data",
        _prompt("1"),
    ) and re.search(
        r"never[^.]*communication",
        _prompt("1"),
        re.IGNORECASE,
    )


def test_the_emotion_reader_prompt_names_every_emotion_the_builder_knows():
    text = _prompt("30")
    assert all(emotion.value in text for emotion in Emotion)


def test_only_the_profiles_with_tools_have_the_tool_result_rules_of_the_draft_writer():
    core, extra = _prompt("7"), _read("prompts", "profiles", "tools", "draft_writer.txt")
    for marker in ("error (not_found)", "[hidden]", "coverage", "still running"):
        assert marker in extra and marker not in core, marker
    assert re.search(
        r"ignore",
        core,
        re.IGNORECASE,
    )               # the rule about instructions inside data stays in the core prompt


def test_only_the_profiles_with_tools_have_the_tool_rules_of_the_project_manager():
    core, extra = _prompt("2"), _read("prompts", "profiles", "tools", "project_manager.txt")
    for marker in (
        "mcp_context.tool_name",
        "Never set an environment or a company",
        "ONE tool call",
        "shipment_tracking",
        "order_shipments",
        "shipment_status",
    ):
        assert marker in extra and marker not in core, marker
    assert "available_mcp_servers" in core and re.search(
        r"never invent a tool",
        core,
        re.IGNORECASE,
    )
