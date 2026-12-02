from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `check_known_names()`, `Step`, `check_data_flow()`, `check_profile_references()`, `check_step_names()`, `ProfileTables`, `models_view()`,
# `schemas_view()`, `FlowBuilder`, `StepBuilder`; the tests also use it.
# Path: engine/application/assembly/helpers/check_known_names.py, engine/domain/base_objects/step/step.py, engine/domain/operations/assembly/check_data_flow.py,
# engine/domain/operations/assembly/check_profile_references.py, engine/domain/operations/assembly/check_step_names.py, scripts/tables/profile_tables.py,
# session_runtime/application/runtime/dashboard/helpers/model_views.py, session_runtime/application/runtime/dashboard/helpers/schema_views.py and 2 more files
# Used for: What runs a step: one call to a model (`llm`), one call to a model for each planned action (`llm_per_action`), or plain code with no model and no
# prompt (`code`).
class StepKind(ValueEnum):
    """What runs a step: one call to a model (`llm`), one call to a model for each planned action (`llm_per_action`), or plain code with no model and no prompt (`code`)."""
    LLM = "llm"
    LLM_PER_ACTION = "llm_per_action"
    CODE = "code"
