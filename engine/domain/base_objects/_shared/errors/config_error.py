from engine.domain.base_objects._shared.errors.domain_error import DomainError


# Used by: `PauseMaker`, `ResumeHandler`, `StepCaller`, `StateInputs`, `GestureBuilder`, `build_code_step()`, `named_function()`, `StepBuilder`, `PromptReader`,
# `AgentConfiguration` and 5 more; the tests also use it.
# Path: application/engine/flow/pause_maker.py, application/engine/flow/resume_handler.py, application/engine/llm/step_caller.py,
# application/engine/profile/state_inputs.py, application/engine/steps/code/gesture_builder.py, application/engine/steps/code/helpers/code_steps.py,
# application/engine/steps/helpers/named_functions.py, application/engine/steps/step_builder.py and 7 more files
# Used for: A file of the configuration cannot be used.
class ConfigError(DomainError, ValueError):
    """A file of the configuration cannot be used. The message names the file.

    It is a ValueError too, as it was in the code before the domain was rewritten, so a caller that catches ValueError still works.
    """
