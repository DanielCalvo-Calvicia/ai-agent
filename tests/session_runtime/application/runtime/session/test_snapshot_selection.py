"""T-12.18: a message gets its profile, flow, steps, models and tools from the CURRENT snapshot of the engine, and keeps it while it runs; a question that waits keeps the snapshot
its run began with."""
import dataclasses

from session_runtime.application.runtime.messages.messages import INVALID_PROFILE
from tests.application.engine.flow.helpers import ASK, TRIAGE, ok, text, verdict
from tests.application.engine.session.helpers import CONFIG, Stack
from tests.application.fakes import ScriptedLLM, model_over
from tests.application.engine.flow.helpers import EDITED, SAFE, goal
from tests.application.engine.profile.helpers import NO_ACTIONS

ASKING = [ok(**{**TRIAGE, **ASK}), text("Which customer do you mean?")]
PLAIN = [ok(**TRIAGE), ok(**NO_ACTIONS), ok(**SAFE), ok(**goal("draft")), ok(**EDITED)]


def _stack(*script):
    stack = Stack(*script)
    stack.start("ann", None, "a chat")
    return stack


def _without(configuration, name):
    profiles = dict(configuration.profiles)
    del profiles[name]
    return dataclasses.replace(configuration, profiles=profiles)


def _pins(stack):
    return dict(stack.catalog._pins)


# ---- the next message gets the new snapshot -------------------------------------------------------------------------------------------------

def test_a_profile_removed_by_a_reload_is_refused_with_the_generic_answer_and_the_one_before_was_served():
    stack = _stack(
        ok(**TRIAGE),
        *PLAIN,
    )
    assert stack.send("m", profile="identification").success is True
    stack.swap_configuration(_without(CONFIG, "identification"))
    refused = stack.send("m", profile="identification")
    assert (refused.success, refused.error_code) == (False, INVALID_PROFILE)
    assert stack.send("hello").error_code != INVALID_PROFILE          # default is still served


def test_a_profile_added_by_a_reload_is_served_by_the_next_message():
    stack = _stack(
        ok(**TRIAGE),
        ok(**TRIAGE),
    )
    assert stack.send("m", profile="identification").success is True
    stack.swap_configuration(_without(CONFIG, "identification"))
    assert stack.send("m", profile="identification").error_code == INVALID_PROFILE
    stack.swap_configuration(CONFIG)
    assert stack.send("m", profile="identification").success is True


def test_a_message_reads_the_snapshot_once_and_lets_it_go_when_it_ends():
    stack = _stack(*PLAIN)
    stack.send("what is the stock of C1?")
    assert _pins(stack) == {} and stack.catalog.versions() == (1,)


# ---- a run keeps its snapshot ---------------------------------------------------------------------------------------------------------------

def test_a_run_in_progress_is_never_changed_by_a_reload_that_happens_while_it_runs():
    stack = _stack(ok(**TRIAGE))
    swapped = []

    class SwappingLLM(ScriptedLLM):
        def ask(self, request, tools=None):
            if not swapped:
                swapped.append(stack.swap_configuration(_without(CONFIG, "identification")))
            return super().ask(request, tools)

    swapping = SwappingLLM(ok(**TRIAGE))
    stack.selector._model = model_over(swapping)
    stack.selector._runners.clear()
    first = stack.send("m", profile="identification")
    assert first.success is True and swapped and stack.catalog.current().version == 2
    assert stack.send("m", profile="identification").error_code == INVALID_PROFILE
    assert _pins(stack) == {}


# ---- a question that waits keeps its snapshot -----------------------------------------------------------------------------------------------

def test_a_question_keeps_the_snapshot_it_began_with_and_is_answered_on_it_after_a_reload():
    stack = _stack(
        *ASKING,
        verdict("answered", "customer C1"),
        *PLAIN,
    )
    first = stack.send("what are the orders?", profile="special")
    assert first.awaiting_user_input is True and stack.session().pause.run.snapshot_version == 1 and _pins(stack) == {1: 1}
    stack.swap_configuration(_without(CONFIG, "special"))
    assert stack.catalog.versions() == (
        1,
        2,
    )                              # the old snapshot is kept: a question refers to it
    second = stack.send("C1", profile="special", pause_id="pause-1")
    assert second.success is True and second.response == "The final answer." and stack.session().pause is None
    assert _pins(stack) == {} and stack.catalog.versions() == (2,)         # answered: the old snapshot is let go
    assert stack.send("again", profile="special").error_code == INVALID_PROFILE


def test_a_question_thrown_away_or_replaced_lets_its_snapshot_go():
    stack = _stack(
        *ASKING,
        ok(**TRIAGE),
    )
    stack.send("what are the orders?", profile="special")
    stack.swap_configuration(CONFIG)
    assert stack.catalog.versions() == (1, 2) and _pins(stack) == {1: 1}
    thrown = stack.send("never mind", profile="identification")
    assert thrown.discarded_pause is True and _pins(stack) == {} and stack.catalog.versions() == (2,)


def test_ending_the_session_lets_the_snapshot_of_its_question_go():
    stack = _stack(*ASKING)
    stack.send("what are the orders?", profile="special")
    stack.swap_configuration(CONFIG)
    assert _pins(stack) == {1: 1}
    from session_runtime.application.dtos.inbound.end_session.end_session_request_dto import EndSessionRequestDTO
    stack.service.end_session(EndSessionRequestDTO(user_id="user-1", session_id="session-1"))
    assert _pins(stack) == {} and stack.catalog.versions() == (2,)


def _four_questions_on_four_snapshots(stack):
    """Four sessions each ask a question on a different snapshot (a reload after each one): the fourth reload leaves four old snapshots, one more than the engine keeps."""
    for number in range(1, 5):
        if number > 1:
            stack.start()
        stack.send("what are the orders?", session_id=f"session-{number}", profile="special")
        stack.swap_configuration(CONFIG)
    assert stack.catalog.versions() == (
        2,
        3,
        4,
        5,
    )          # the fourth reload passed the cap: the oldest snapshot, with its question, is dropped


def test_a_question_whose_snapshot_the_engine_dropped_is_discarded_and_the_answer_says_so():
    stack = _stack(
        *ASKING * 4,
        ok(**TRIAGE),
    )
    _four_questions_on_four_snapshots(stack)
    assert stack.catalog.get(1) is None and stack.catalog.get(2) is not None       # only the oldest was dropped
    assert stack.session("session-1").pause is not None
    answer = stack.send("never mind", session_id="session-1", profile="identification")
    assert answer.success is True and answer.discarded_pause is True and stack.session("session-1").pause is None
    assert 1 not in _pins(stack)


def test_an_answer_to_a_question_whose_snapshot_is_gone_says_the_question_is_not_found():
    stack = _stack(*ASKING * 4)
    _four_questions_on_four_snapshots(stack)
    answer = stack.send("C1", session_id="session-1", profile="special", pause_id="pause-1")
    assert (answer.success, answer.error_code) == (False, "PAUSE_NOT_FOUND")
    assert stack.session("session-1").pause is None


def test_a_question_on_a_snapshot_that_is_kept_is_still_answered_on_it():
    stack = _stack(
        *ASKING * 4,
        verdict("answered", "customer C1"),
        *PLAIN,
    )
    _four_questions_on_four_snapshots(stack)
    answer = stack.send("C1", session_id="session-2", profile="special", pause_id="pause-2")
    assert answer.success is True and answer.response == "The final answer." and stack.catalog.get(2) is None
