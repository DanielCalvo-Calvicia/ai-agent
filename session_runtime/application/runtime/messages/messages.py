"""The fixed sentences the user, a model or a client hears from the application. Four groups, one section each:

- actions: Why an action did not run, as the writer reads it from the action. `{cap}` and `{ids}` are filled in by the step.
- pauses: What the user hears when a run that asked a question is cut short, is not answered, or has nothing specific to ask.
- refusals: The refusals of a request (PR-005 section 6): the error code, the technical reason for `message` and the apology that is spoken.
- tool caller: Why the fast flow's tool caller made no call or got no answer (ADR-019).
"""

# ---- why an action did not run (`{cap}` and `{ids}` are filled in by the step)
NO_RESULT = "The step did not produce a result."
MCP_CAP_REACHED = ("The step was not run: the limit of {cap} tool calls for one message was reached, "
                   "so only the first {cap} could be done.")
UNRESOLVABLE = "The step could not run: circular or unknown dependencies."
UNKNOWN_DEPENDENCIES = "The step depends on unknown steps: {ids}."
FAILED_DEPENDENCIES = "The step was skipped because a step it needs failed: {ids}."

# ---- what the user hears when a question is cut short, not answered, or has nothing specific to ask
STOPPED_TEXT = "Okay, I stopped that. What would you like to do next?"
DECLINED_TEXT = "Okay, I will not do that."
FALLBACK_MESSAGE = "I did not understand your reply. Could you answer my question, or tell me to stop?"
DEFAULT_CLARIFICATION = "Additional information is required to proceed. Please provide more details."

# ---- the refusals of a request (one generic refusal for an unknown profile and a wrong token)
INVALID_PROFILE = "INVALID_PROFILE"
PROFILE_REQUIRED = "PROFILE_REQUIRED"
PROFILE_MISMATCH = "PROFILE_MISMATCH"
PAUSE_NOT_FOUND = "PAUSE_NOT_FOUND"
INVALID_REQUEST = "INVALID_REQUEST"

# code -> (the technical reason, the apology to say)
REFUSALS = {
    INVALID_PROFILE: (
        "Invalid profile or token.",
        "Sorry, I cannot use that profile. Please check the profile and its token.",
    ),
    PROFILE_REQUIRED: (
        "The request names no profile, and the service runs on packs: a profile is required.",
        "Sorry, I need to know which profile to use. Please say it in the request as <pack>-<profile>.",
    ),
    PROFILE_MISMATCH: (
        "The question that is waiting for an answer belongs to another profile.",
        "Sorry, that answer is for another conversation step. Please answer it with the same profile.",
    ),
    PAUSE_NOT_FOUND: (
        "No question is waiting with that pause_id.",
        "Sorry, I am not waiting for that answer any more. Please say it again as a new message.",
    ),
    INVALID_REQUEST: (
        "The request is not valid.",
        "Sorry, I did not get a valid request. Please try again.",
    ),
}

# ---- why the fast flow's tool caller made no call or got no answer
ONE_CALL_ONLY = "The fast path makes one tool call per request, so this one was not made: it has to be asked for separately."
INCOMPLETE_CALL = "The tool call was not complete (the tool or its arguments are missing), so it was not made."
NO_TOOLS = "No tool can be called here."
TOOL_NO_RESULT = "The tool did not answer."
