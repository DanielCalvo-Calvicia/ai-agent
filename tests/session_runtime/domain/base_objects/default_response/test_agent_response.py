"""T-14.2: `AgentResponse`, the text the agent says to the user (`user_goal.agent_response`). Unlike the other texts of the response it may be blank."""
import dataclasses

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.default_response.user_goal.value_objects.agent_response import AgentResponse


class TestAgentResponse:
    def test_it_holds_a_text(self):
        assert AgentResponse("You have 3 open orders.").value == "You have 3 open orders."

    @pytest.mark.parametrize("blank_text", ["", " ", "\n"])
    def test_it_may_be_blank(self, blank_text):
        assert AgentResponse(blank_text).value == blank_text

    def test_it_is_blank_by_default(self):
        assert AgentResponse().value == ""

    @pytest.mark.parametrize("not_a_text", [None, 1, 1.5, ["a"], {"a": 1}, True])
    def test_a_value_that_is_not_a_text_is_refused(self, not_a_text):
        with pytest.raises(InvalidValue):
            AgentResponse(not_a_text)

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            AgentResponse("a").value = "b"

    def test_two_with_the_same_text_are_equal(self):
        assert AgentResponse("a") == AgentResponse("a") and AgentResponse("a") != AgentResponse("b")

    def test_the_repr_hides_the_users_words(self):
        assert "secret reply" not in repr(AgentResponse("secret reply"))
