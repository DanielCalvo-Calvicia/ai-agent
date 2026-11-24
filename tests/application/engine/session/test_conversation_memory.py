"""Cases of the old `test_agent_behavior.py`, `test_resume.py` and `test_profile_api.py` that no new test covered (T-10.16): the memory of a session, a stop, and what an answer to a question may carry."""
from session_runtime.application.runtime.messages.messages import STOPPED_TEXT
from tests.application.engine.flow.helpers import TRIAGE, ok, verdict
from tests.application.engine.session.helpers import TOKEN, Stack
from tests.session_runtime.application.runtime.session.test_message_service import ASKING, PLAIN


def _stack(*script, **stack_options):
    stack = Stack(*script, **stack_options)
    stack.start("ann", None, "a chat")
    return stack


def test_the_history_and_the_waiting_question_of_a_session_never_reach_another_session():
    stack = _stack(
        *ASKING,
        ok(**TRIAGE),
    )
    other = stack.start("bob", None, "another chat").session_id
    first = stack.send(
        "secret of A",
        profile="special",
    )                                       # session-1 asks a question and waits
    assert first.awaiting_user_input is True
    stack.send("hello from B", profile="identification", session_id=other)
    assert stack.llm.requests[-1].message.content.value == "hello from B"                      # no "Conversation so far" from the other session
    assert stack.session().pause is not None and stack.session(other).pause is None
    assert [entry.message for entry in stack.session(other).history.entries] == ["hello from B"]
    assert [entry.message for entry in stack.session().history.entries] == ["secret of A"]


def test_a_question_and_its_answer_are_both_remembered_in_the_order_they_happened():
    """DIFFERS from the old service on purpose of the new `Session`: the old history held the first message, the answer and the final reply (the question the robot asked was not
    in it); the new one keeps one entry per request, so the paused request is remembered WITH the question as its reply, then the answer with the final reply."""
    stack = _stack(
        *ASKING,
        verdict("answered", "Ana, Luis, Pepe and Mia"),
        *PLAIN,
    )
    stack.send("My family has 4 people", profile="special")
    stack.send("Ana, Luis, Pepe and Mia", profile="special", pause_id="pause-1")
    assert [(entry.message, entry.reply) for entry in stack.session().history.entries] == [
        ("My family has 4 people", "Which customer do you mean?"),
        ("Ana, Luis, Pepe and Mia", "The final answer."),
    ]
    assert [message.content.value for message in stack.session().messages()][0] == "My family has 4 people"


def test_after_a_stop_the_next_message_is_a_new_request_with_the_history_in_front_of_it():
    stack = _stack(
        *ASKING,
        verdict("stop"),
        *PLAIN,
    )
    stack.send("Make a table of my family", profile="special")
    assert stack.send("stop", profile="special", pause_id="pause-1").response == STOPPED_TEXT
    before = len(stack.llm.requests)
    answer = stack.send("What is 2+2?", profile="special")
    assert answer.response == "The final answer." and answer.awaiting_user_input is False
    first = stack.llm.requests[before]
    assert first.response_format.name.value.startswith("triage_specialist") and first.message.content.value.startswith("Conversation so far:")     # a new request, not checked as an answer
    assert first.message.content.value.endswith("Current user message:\nWhat is 2+2?")


def test_the_token_is_still_checked_on_the_answer_and_the_question_keeps_waiting():
    stack = _stack(*ASKING)
    stack.send("what are the orders?", profile="identification" if False else "special")
    answer = stack.send("C1", profile="special", token="a-wrong-token", pause_id="pause-1")
    assert (
        answer.success,
        answer.error_code,
    ) == (
        False,
        "INVALID_PROFILE",
    ) and stack.session().pause is not None and stack.session().pause.pause_id.value == "pause-1"


def test_the_inputs_of_an_answer_are_ignored_so_a_bad_input_cannot_fail_the_answer():
    stack = _stack(
        *ASKING,
        verdict("answered", "customer C1"),
        *PLAIN,
    )
    stack.send("what are the orders?", profile="special")
    answer = stack.send(
        "C1",
        profile="special",
        pause_id="pause-1",
        inputs={"nonsense": {"deep": 1}},
    )
    assert answer.success is True and answer.error_code is None and answer.response == "The final answer."


def test_the_token_the_stack_sends_by_default_is_the_known_one():
    assert TOKEN and _stack(*PLAIN).send("hello", profile="special").success is True
