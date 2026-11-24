from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.flow.value_objects.flow_name import FlowName
from engine.domain.base_objects.flow.value_objects.hook_name import HookName
from engine.domain.base_objects.flow.value_objects.step_ref import StepRef
from engine.domain.base_objects.mcp.value_objects.tool_limit import ToolLimit
from engine.domain.base_objects.model_set.value_objects.model_choice import ModelChoice
from engine.domain.base_objects.step.value_objects.step_name import StepName

# The keys of a `flows/*.json`. Another key is a typo and is refused.
KNOWN_KEYS = (
    "schema_version",
    "name",
    "about",
    "steps",
    "on_pause",
    "on_resume",
    "result_from",
    "tools",
    "models",
)


# Used by: `build_config_objects()`, `BuiltFlow`, `PauseMaker`, `ResumeHandler`, `ToolScopes`, `AgentConfiguration`, `ConfigObjects`, `Profile`,
# `check_data_flow()`, `check_profile_references()` and 2 more; the tests also use it.
# Path: engine/application/assembly/helpers/build_config_objects.py, session_runtime/domain/base_objects/session_objects/flow_run/value_objects/built_flow.py, session_runtime/application/runtime/flow/pause_maker.py,
# session_runtime/application/runtime/flow/resume_handler.py, session_runtime/application/selector/tool_scopes.py, engine/domain/base_objects/agent_configuration/agent_configuration.py,
# engine/domain/base_objects/agent_configuration/value_objects/config_objects.py, engine/domain/base_objects/profile/profile.py and 4 more files
# Used for: The DECLARATION of a flow (a `flows/<name>.json`): the steps it runs in order, the rules of each place, the hooks for a run that asks the user, the
# step its result comes from, and the limits it puts on tools and models.
@dataclass(frozen=True)
class Flow:
    """The DECLARATION of a flow (a `flows/<name>.json`): the steps it runs in order, the rules of each place, the hooks for a run that asks the user,
    the step its result comes from, and the limits it puts on tools and models.

    It runs nothing: building the steps and running them is the application's. What the old object held as functions (how its steps are built, where
    to jump, how its result is made, what state it starts with) is data here, or a rule in `helpers/`.
    """
    name: FlowName
    steps: Tuple[StepRef, ...]
    result_from: StepName
    about: str = ""
    on_pause: Optional[HookName] = None
    on_resume: Optional[HookName] = None
    tools: Optional[ToolLimit] = None
    models: Optional[ModelChoice] = None

    def __post_init__(self) -> None:
        steps = tuple(self.steps)
        if not steps:
            raise InvalidValue("steps must be a list of steps")
        names = [ref.step.value for ref in steps]
        if len(set(names)) != len(names):
            raise InvalidValue(f"a step is listed twice in the flow: {names}")
        if self.result_from.value not in names:
            raise InvalidValue(f"result_from {self.result_from.value!r} is not a step of the flow")
        if any(ref.pause_if is not None for ref in steps) and (self.on_pause is None or self.on_resume is None):
            raise InvalidValue("a flow with a step that can ask the user needs `on_pause` and `on_resume`")
        object.__setattr__(self, "steps", steps)

    @property
    def step_names(self) -> Tuple[str, ...]:
        return tuple(ref.step.value for ref in self.steps)

    @property
    def can_ask(self) -> bool:
        """Whether the flow can stop and ask the user: it has both hooks."""
        return self.on_pause is not None and self.on_resume is not None

    @classmethod
    def from_dict(cls, definition: Mapping[str, Any], name: Optional[str] = None) -> "Flow":
        """A flow from a `flows/<name>.json`. `schema_version` is the application's check; the name is `name`, or the one in the file."""
        unknown = [key for key in definition if key not in KNOWN_KEYS]
        if unknown:
            raise InvalidValue(f"unknown key {unknown[0]!r}. Keys: {', '.join(KNOWN_KEYS)}")
        steps = definition.get("steps")
        if not isinstance(steps, list) or not steps:
            raise InvalidValue("steps must be a list of steps")
        if definition.get("result_from") is None:
            raise InvalidValue("no result_from: say which step produces the result of the flow")
        about = definition.get("about", "")
        if not isinstance(about, str):
            raise InvalidValue("about must be a text")
        step_refs = []
        for entry in steps:
            step_refs.append(StepRef.from_entry(entry))
        on_pause = None
        if definition.get("on_pause") is not None:
            on_pause = HookName.of(definition["on_pause"])
        on_resume = None
        if definition.get("on_resume") is not None:
            on_resume = HookName.of(definition["on_resume"])
        tools = None
        if definition.get("tools") is not None:
            tools = ToolLimit.from_value(definition["tools"])
        models = None
        if definition.get("models") is not None:
            models = ModelChoice.from_value(definition["models"])
        return cls(
            name=FlowName(name if name is not None else definition.get("name")),
            steps=tuple(step_refs),
            result_from=StepName(definition["result_from"]),
            about=about,
            on_pause=on_pause,
            on_resume=on_resume,
            tools=tools,
            models=models,
        )

    def to_dict(self) -> Dict[str, Any]:
        """The flow as a file has it (without `schema_version`), leaving out what it has not."""
        definition: Dict[str, Any] = {"name": self.name.value}
        if self.about:
            definition["about"] = self.about
        definition["steps"] = [ref.to_entry() for ref in self.steps]
        if self.on_pause is not None:
            definition["on_pause"] = self.on_pause.value
        if self.on_resume is not None:
            definition["on_resume"] = self.on_resume.value
        definition["result_from"] = self.result_from.value
        if self.tools is not None:
            definition["tools"] = self.tools.to_dict()
        if self.models is not None:
            definition["models"] = self.models.to_value()
        return definition
