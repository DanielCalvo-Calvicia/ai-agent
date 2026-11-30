"""T-10.3: the fixed sentences are the ones of the old code, word for word (copied here as literals from `old/application`), so what the user hears does not change."""
from session_runtime.application.runtime.messages import messages


def test_the_refusals_keep_their_codes_reasons_and_apologies():
    assert (messages.INVALID_PROFILE, messages.PROFILE_MISMATCH, messages.PAUSE_NOT_FOUND) == (
        "INVALID_PROFILE",
        "PROFILE_MISMATCH",
        "PAUSE_NOT_FOUND",
    )
    assert messages.REFUSALS["INVALID_PROFILE"] == (
        "Invalid profile or token.",
        "Sorry, I cannot use that profile. Please check the profile and its token.",
    )
    assert messages.REFUSALS["PROFILE_MISMATCH"] == (
        "The question that is waiting for an answer belongs to another profile.",
        "Sorry, that answer is for another conversation step. Please answer it with the same profile.",
    )
    assert messages.REFUSALS["PAUSE_NOT_FOUND"] == (
        "No question is waiting with that pause_id.",
        "Sorry, I am not waiting for that answer any more. Please say it again as a new message.",
    )


def test_the_new_refusal_of_a_request_the_domain_refuses_exists_and_the_apology_can_be_spoken():
    reason, apology = messages.REFUSALS[messages.INVALID_REQUEST]
    assert messages.INVALID_REQUEST == "INVALID_REQUEST" and reason and apology.startswith("Sorry")


def test_the_refusals_do_not_say_whether_a_profile_exists():
    reasons = " ".join(" ".join(pair) for pair in messages.REFUSALS.values()).lower()
    assert "unknown" not in reasons and "disabled" not in reasons and "wrong token" not in reasons


def test_what_the_user_hears_when_a_question_is_not_answered():
    assert messages.STOPPED_TEXT == "Okay, I stopped that. What would you like to do next?"
    assert messages.DECLINED_TEXT == "Okay, I will not do that."
    assert messages.FALLBACK_MESSAGE == "I did not understand your reply. Could you answer my question, or tell me to stop?"
    assert messages.DEFAULT_CLARIFICATION == "Additional information is required to proceed. Please provide more details."


def test_why_an_action_did_not_run():
    assert messages.NO_RESULT == "The step did not produce a result."
    assert messages.MCP_CAP_REACHED.format(cap=5) == (
        "The step was not run: the limit of 5 tool calls for one message was reached, so only the first 5 could be done.")
    assert messages.UNRESOLVABLE == "The step could not run: circular or unknown dependencies."
    assert messages.UNKNOWN_DEPENDENCIES.format(ids="a1, a2") == "The step depends on unknown steps: a1, a2."
    assert messages.FAILED_DEPENDENCIES.format(ids="a1") == "The step was skipped because a step it needs failed: a1."


def test_why_the_tool_caller_made_no_call():
    assert messages.ONE_CALL_ONLY == "The fast path makes one tool call per request, so this one was not made: it has to be asked for separately."
    assert messages.INCOMPLETE_CALL == "The tool call was not complete (the tool or its arguments are missing), so it was not made."
    assert messages.NO_TOOLS == "No tool can be called here."
    assert messages.TOOL_NO_RESULT == "The tool did not answer."
