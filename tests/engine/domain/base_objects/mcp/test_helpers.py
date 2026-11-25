"""T-09.5: what the domain can do with a tree of actions and the answer of a tool (base_objects/mcp/helpers). Ported from `TestActionTree` of
old/tests/test_units.py, the first part of old/tests/test_direct_call.py and the checks of old/tests/test_read_only_tools.py that need no server."""
import pytest

from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from session_runtime.domain.base_objects.default_response.action import Action
from engine.domain.base_objects.mcp.helpers.action_outputs import with_outputs
from session_runtime.domain.base_objects.default_response.action.action import BLOCKED_BY_CONFIRMATION
from engine.domain.base_objects.mcp.helpers.contract_shape import has_contract_shape
from engine.domain.base_objects.mcp.helpers.read_only_check import NOT_OFFERED, NOT_READ_ONLY, read_only_refusal
from session_runtime.domain.base_objects.session_objects.tool_call.value_objects.direct_call import DirectCall


def _action(action_id, action_type="analysis"):
    # the old tests used "cognitive_task", which is not a type of the schema; "analysis" is
    return Action.of(id=action_id, description="d", action_type=action_type)


class TestActionTree:
    """Ported from old/tests/test_units.py, class TestActionTree."""

    def test_no_subactions(self):
        assert _action("a").subaction_list() == []

    def test_subactions_come_as_a_list_in_the_order_they_were_read(self):
        # the old test also gave a list; the new Action always keeps its subactions by id, so only that form exists
        parent, first, second = _action("a"), _action("b"), _action("c")
        parent.subactions = {"b": first, "c": second}
        assert parent.subaction_list() == [first, second]

    def test_action_type(self):
        assert _action("a", "mcp_tool_call").type_name() == "mcp_tool_call"
        assert _action("a", None).type_name() is None

    def test_blocking_marks_only_mcp_actions_at_every_level(self):
        top_mcp = _action("a", "mcp_tool_call")
        top_plain = _action("b")
        nested_mcp = _action("c", "mcp_tool_call")
        top_plain.subactions = {"c": nested_mcp}

        for action in (top_mcp, top_plain):
            action.block_mcp_calls()

        assert top_mcp.error.value == BLOCKED_BY_CONFIRMATION
        assert nested_mcp.error.value == BLOCKED_BY_CONFIRMATION
        assert top_plain.error is None

    def test_every_action_comes_after_its_subactions_in_plan_order(self):
        child_a, child_b = _action("1.1"), _action("1.2")
        first, second = _action("1"), _action("2")
        first.subactions = {"1.1": child_a, "1.2": child_b}
        assert [action.id.value for action in Action.in_execution_order([
            first,
            second,
        ])] == [
            "1.1",
            "1.2",
            "1",
            "2",
        ]

    def test_the_order_goes_down_to_every_level(self):
        grandchild, child, top = _action("1.1.1"), _action("1.1"), _action("1")
        child.subactions = {"1.1.1": grandchild}
        top.subactions = {"1.1": child}
        assert [action.id.value for action in Action.in_execution_order([top])] == [
            "1.1.1",
            "1.1",
            "1",
        ]


class TestWithOutputs:
    def test_the_results_of_the_dependencies_are_added_and_the_base_is_not_changed(self):
        base = {"action": "a"}
        context = with_outputs(base, {"a0": "17 orders"}, {})
        assert context == {
            "action": "a",
            "dependency_outputs": {"a0": "17 orders"},
        } and base == {"action": "a"}

    def test_the_results_of_the_subactions_are_added_only_when_there_are_some(self):
        assert "subaction_outputs" not in with_outputs({}, {}, {})
        assert with_outputs({}, {}, {"1.1": "x"})["subaction_outputs"] == {"1.1": "x"}


def _tool_action(**changes):
    values = dict(
        id="1",
        description="read",
        action_type="mcp_tool_call",
        server_id="s",
        tool_name="t",
        parameters={"a": 1},
    )
    values.update(changes)
    return Action.of(**values)


class TestDirectCallOf:
    """Ported from old/tests/test_direct_call.py (what an action says)."""

    def test_an_independent_tool_action_with_a_complete_context_is_a_direct_call(self):
        assert DirectCall.of_action(_tool_action()) == DirectCall.of("t", {"a": 1})

    @pytest.mark.parametrize(
        "changes",
        [
            # it needs the result of another action
            {"dependencies": ["2"]},
            # not a tool call
            {"action_type": "generation"},
            # no parameters: the context is not built
            {"parameters": {}},
            {"tool_name": None},
        ],
    )
    def test_anything_else_is_left_to_the_model(self, changes):
        assert DirectCall.of_action(_tool_action(**changes)) is None

    def test_an_action_with_subactions_is_left_to_the_model(self):
        parent = _tool_action()
        parent.subactions = {"1.1": _tool_action(id="1.1")}
        assert DirectCall.of_action(parent) is None

    def test_an_action_with_no_type_is_left_to_the_model(self):
        assert DirectCall.of_action(_tool_action(action_type=None)) is None


class TestReadOnlyRefusal:
    """The fast path runs only tools that change nothing (ADR-019, T-08.4); the text of each refusal is the old one."""

    @staticmethod
    def _offered(read_only):
        return ToolDefinition.of("customer_card", "d", {"type": "object"}, read_only=read_only)

    def test_a_read_only_tool_may_run(self):
        assert read_only_refusal(
            "customer_card",
            self._offered(True),
        ) is None

    def test_a_tool_that_does_not_say_it_is_read_only_is_refused(self):
        assert read_only_refusal(
            "customer_card",
            self._offered(False),
        ) == NOT_READ_ONLY.format(tool="customer_card")

    def test_a_tool_no_server_offers_is_refused_as_not_offered_not_as_not_read_only(self):
        text = read_only_refusal("order_shipments", None)
        assert text == NOT_OFFERED.format(tool="order_shipments") and "read-only" not in text

    def test_the_texts_name_the_tool(self):
        assert "'customer_card'" in NOT_READ_ONLY.format(tool="customer_card") and "'x'" in NOT_OFFERED.format(tool="x")


@pytest.mark.parametrize(
    "text, clean",
    [
        ("status: ok\nreturned: 1", True),
        ("returned: 2\ntotal: 2", True),
        ("coverage: the orders\n\nNo.|S", True),
        ("  \nstatus: ok", True),
        ('{"data": {"rows": []}}', False),
        ("No.|Status\nSO-1|Open", False),
        ("HTTP/1.1 200 OK", False),
        ("", False),
    ],
)
def test_an_answer_with_the_lines_of_the_contract_is_already_clean(text, clean):
    """Ported from old/tests/test_direct_call.py."""
    assert has_contract_shape(text) is clean
