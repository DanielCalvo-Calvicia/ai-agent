from engine.domain.base_objects._shared.errors.domain_error import DomainError


# Used by: `PauseMaker`, `ResumeHandler`, `StepCaller`, `StateInputs`, `GestureBuilder`, `build_code_step()`, `named_function()`, `StepBuilder`, `PromptReader`,
# `AgentConfiguration` and 5 more; the tests also use it.
# Path: session_runtime/application/runtime/flow/pause_maker.py, session_runtime/application/runtime/flow/resume_handler.py, session_runtime/application/runtime/llm/step_caller.py,
# session_runtime/application/selector/state_inputs.py, session_runtime/application/runtime/steps/code/gesture_builder.py, session_runtime/application/runtime/steps/code/helpers/code_steps.py,
# session_runtime/application/runtime/steps/helpers/named_functions.py, session_runtime/application/selector/step_builder.py and 7 more files
# Used for: A file of the configuration cannot be used.
class ConfigError(DomainError, ValueError):
    """A file of the configuration cannot be used. The message names the file.

    It is a ValueError too, as it was in the code before the domain was rewritten, so a caller that catches ValueError still works.
    """
