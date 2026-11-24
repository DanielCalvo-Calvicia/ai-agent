from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `AgentAssembler`, `_keep_the_ones_without_problems()`, `_build_each()`, `_problem_key_of()`, `build_config_objects()`, `check_known_names()`,
# `FileExistenceCheck`, `PromptReader`, `ProblemKey`, `check_profile_references()` and 2 more; the tests also use it.
# Path: engine/application/assembly/agent_assembler.py, engine/application/assembly/helpers/build_config_objects.py,
# engine/application/assembly/helpers/check_known_names.py, engine/application/services/files/file_existence_check.py, engine/application/services/files/prompt_reader.py,
# engine/domain/base_objects/agent_configuration/value_objects/problem_key.py, engine/domain/operations/assembly/check_profile_references.py,
# engine/domain/operations/assembly/check_step_names.py and 1 more files
# Used for: The kinds of file the configuration of the agent is made of; a problem is always about one of them.
class ProblemKind(ValueEnum):
    """The kinds of file the configuration of the agent is made of; a problem is always about one of them."""
    PROFILES = "profiles"
    FLOWS = "flows"
    STEP_DEFS = "step_defs"
    MODEL_SETS = "model_sets"
    STATE_FIELDS = "state_fields"
