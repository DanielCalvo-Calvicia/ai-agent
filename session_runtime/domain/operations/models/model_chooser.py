from typing import Mapping, Optional

from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects.model_set.model_set import ModelSet
from engine.domain.base_objects.model_set.value_objects.fallback_list import FallbackList
from engine.domain.base_objects.profile.profile import Profile
from session_runtime.domain.operations.models.resolve_models import resolve_models


# Used by: `ProfileTables`, `Clarifier`, `StepCaller`, `FlowBuilder`; the tests also use it.
# Path: scripts/tables/profile_tables.py, session_runtime/application/runtime/flow/clarifier.py, session_runtime/application/runtime/llm/step_caller.py,
# session_runtime/application/selector/flow_builder.py
# Used for: Which models answer a step of a flow for one profile, as an ordered list: the first answers, the next ones are tried when it is out of capacity
# (ADR-014).
class ModelChooser:
    """Which models answer a step of a flow for one profile, as an ordered list: the first answers, the next ones are tried when it is out of capacity
    (ADR-014). The rule (most specific level wins, the whole list is replaced) is `operations/models`; this holds the profile and the model sets. The
    checks the old `ModelResolver` made when it was built are `operations/assembly`, made once at start."""

    _profile: Profile
    _model_sets: Mapping[str, ModelSet]

    def __init__(self, profile: Profile, model_sets: Mapping[str, ModelSet]) -> None:
        self._profile = profile
        self._model_sets = model_sets

    def models_for(self, flow: str, step: str, default: Optional[FallbackList]) -> FallbackList:
        """The models of a step: the profile's choice, else the step's default. A step with neither is a mistake of the configuration."""
        models, _ = resolve_models(self._profile, flow, step, self._model_sets, default)
        if models is None:
            raise ConfigError(f"no model is chosen for the step {step!r} of the flow {flow!r}: the profile names none and the step has no default")
        return models

    def source_for(self, flow: str, step: str) -> str:
        """Where the choice for a step comes from (`overrides.project_manager`, `models (set claude_mixed)`, `step default`)."""
        return resolve_models(self._profile, flow, step, self._model_sets, None)[1]
