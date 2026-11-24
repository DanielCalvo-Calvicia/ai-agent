# The two prompts the runtime runs itself (not steps of a flow, so no `step_defs/` file): the check of the user's answer to a question and the question for the
# user. They call a model, so a model set or a profile may give them models; their prompts are part of the code and a profile cannot change them.
RUNTIME_PROMPT_STEPS = ("answer_checker", "user_clarification")
