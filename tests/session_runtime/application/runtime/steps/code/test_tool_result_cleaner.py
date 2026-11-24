"""T-10.7: the raw result of a tool is cleaned unless it already has the contract shape (`_normalize`, T-08.3)."""
import json

from session_runtime.application.runtime.steps.code.action_asker import ActionAsker
from session_runtime.application.runtime.steps.code.tool_result_cleaner import ToolResultCleaner
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from tests.application.fakes import ScriptedLLM
from tests.application.engine.steps.code.helpers import STEPS, Parts, answer_for, nothing_answer, tool_action

CONTRACT = "returned: 2\ncoverage: all\n\nlines"


def _cleaner(llm):
    parts = Parts(llm)
    return ToolResultCleaner(
        ActionAsker(
            parts.caller,
            ModelInputText(),
        ),
        STEPS["data_engineer"],
    ), parts


def test_an_answer_of_the_contract_is_returned_as_it_is_and_no_model_is_asked():
    cleaner, parts = _cleaner(ScriptedLLM())
    assert cleaner.clean(
        tool_action(),
        CONTRACT,
    ) == CONTRACT and parts.llm.requests == []


def test_a_raw_result_goes_to_the_data_engineer_who_sees_it_in_the_action():
    cleaner, parts = _cleaner(ScriptedLLM(answer_for(output="cleaned")))
    action = tool_action()
    assert cleaner.clean(action, "raw   result  with   noise") == "cleaned"
    told = json.loads(parts.llm.requests[0].message.content.value)
    assert told["action"]["output"] == "raw   result  with   noise" and parts.metrics.request_log[0].phase_name == "data_engineer"


def test_when_the_engineer_gives_nothing_the_raw_result_is_kept():
    for response in (nothing_answer(), answer_for(error="no")):
        cleaner, _ = _cleaner(ScriptedLLM(response))
        assert cleaner.clean(
            tool_action(),
            "raw",
        ) == "raw"


def test_a_raw_result_is_put_on_an_action_that_already_has_an_error():
    cleaner, _ = _cleaner(ScriptedLLM(answer_for(output="cleaned")))
    action = tool_action()
    action.mark_failed("from the plan")
    assert cleaner.clean(action, "raw") == "cleaned" and action.output.value == "raw"
