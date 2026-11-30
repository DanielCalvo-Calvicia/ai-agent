from typing import Optional, Union

from engine.domain.operations.failure.failure_kind import FailureKind

# The sentence that says what a step was doing, by step name (the old table was by phase number). A step with none is left out of the apology.
STEP_ACTIVITIES = {
    "triage_specialist": "understanding your request",
    "project_manager": "planning the steps",
    "safety_quality_gatekeeper": "checking that the plan is safe",
    "cognitive_worker": "working on a step",
    "mcp_operator": "using a tool",
    "data_engineer": "cleaning a tool result",
    "draft_writer": "writing the answer",
    "editor_in_chief": "polishing the answer",
    "answer_checker": "reading your answer",                 # the prompt the runtime runs itself, not a step of a flow
    "motion_planner": "working out the movement",
    "user_clarification": "writing a question for you",      # the same
}

# category -> (what happened, why)
EXPLANATIONS = {
    FailureKind.CONNECTION: (
        "I could not reach the language model service",
        "the network or the service is down",
    ),
    FailureKind.TIMEOUT: (
        "the language model service took too long to answer",
        "it may be overloaded",
    ),
    FailureKind.RATE_LIMIT: (
        "the language model service refused more requests for now",
        "the request limit or quota was reached",
    ),
    FailureKind.AUTH: (
        "the language model service did not accept my credentials",
        "the API key is missing, wrong or not allowed to use that model",
    ),
    FailureKind.NOT_FOUND: (
        "the language model service does not know the model I asked for",
        "the model name or the service address is wrong or the model was retired",
    ),
    FailureKind.BAD_REQUEST: (
        "the language model service rejected my request",
        "the request or the answer format I asked for was not accepted",
    ),
    FailureKind.BAD_ANSWER: (
        "the language model answered in a format I could not read",
        "the answer was not the JSON I asked for",
    ),
    FailureKind.REPORTED_ERROR: (
        "one of my steps reported an error and kept failing",
        "the model marked its own answer as an error",
    ),
    FailureKind.UNKNOWN: (
        "something unexpected went wrong on my side",
        "the cause was not recognised",
    ),
}

UNKNOWN_SESSION_APOLOGY = ("Sorry, I could not find this conversation. What happened: the session does not exist "
                           "or was already ended. Why: it was never started or it expired. Please start a new session.")


def kind_of(category: Union[FailureKind, str, None]) -> FailureKind:
    """The kind of a category given as a member or as text; anything that is not a kind is `unknown` (an apology must never fail)."""
    try:
        return FailureKind(category)
    except ValueError:
        return FailureKind.UNKNOWN


def explanation_of(kind: Union[FailureKind, str]) -> str:
    """Short text for a failed step: what happened and why."""
    what, why = EXPLANATIONS[kind_of(kind)]
    return f"{what[0].upper()}{what[1:]} ({why})."


def apology(kind: Union[FailureKind, str], step: Optional[str] = None) -> str:
    """What the user is told: what happened, when (the step, when it has a sentence) and why. A template, not a model call, so it still works when the
    model is what failed. It never includes the text of the error: that can hold request details."""
    what, why = EXPLANATIONS[kind_of(kind)]
    if step in STEP_ACTIVITIES:
        when = f" while {STEP_ACTIVITIES[step]}"
    else:
        when = ""
    return f"Sorry, I could not finish your request. What happened: {what}{when}. Why: {why}. Please try again in a moment."
