import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.flow.flow import Flow
from domain.base_objects.flow.value_objects.flow_name import FlowName
from domain.base_objects.flow.value_objects.step_ref import StepRef
from domain.base_objects.mcp.value_objects.tool_limit import ToolLimit
from domain.base_objects.model_set.value_objects.model_choice import ModelChoice
from domain.base_objects.profile.errors.profile_mismatch import ProfileMismatch
from domain.base_objects.profile.value_objects.default_return import DefaultReturn
from domain.base_objects.profile.value_objects.flow_override import FlowOverride
from domain.base_objects.profile.value_objects.input_needs import InputNeeds
from domain.base_objects.profile.value_objects.profile_hash import ProfileHash
from domain.base_objects.profile.value_objects.profile_name import ProfileName
from domain.base_objects.profile.value_objects.profile_settings import ProfileSettings
from domain.base_objects.profile.value_objects.step_override import StepOverride
from domain.base_objects.profile.value_objects.tested_on import TestedOn
from domain.base_objects.profile.value_objects.token_hash import TokenHash
from domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from domain.base_objects.step.value_objects.state_field import StateField
from domain.base_objects.step.value_objects.step_name import StepName

# The keys of a `profiles/*.json`. Another key is a typo and is refused.
KNOWN_KEYS = ("schema_version", "name", "about", "token_sha256", "flow", "steps", "inputs", "default_return", "models", "tools", "settings",
              "overrides", "flows", "initial_state", "tested", "result_from", "on_pause", "on_resume")
OWN_FLOW_KEYS = ("result_from", "on_pause", "on_resume")      # what a profile that lists its own steps says about them, as a flow file does (T-08.10)
SCHEMA_VERSION = 1
NOT_HASHED = ("token_sha256", "tested")      # the token is a check against a mistake and `tested` is a note: neither changes what a client gets


@dataclass(frozen=True)
class Profile:
    """The DECLARATION of a profile (a `profiles/<name>.json`): what a client asks for. A request runs ONE profile.

    A profile runs one flow, either a flow file it names (`flow`) or its own steps written in the profile (`own_flow`, an anonymous flow named like the
    profile); never both. Around the flow it holds the models (`models`, a set name or a list), the tools it may reach (`tools`; nothing means no limit,
    an empty object means no tool at all), the inputs a client may send (`inputs`), what its answer carries by default (`default_return`) and the changes
    for one step (`overrides`) or one flow (`flows`). The token is only the SHA-256 of what a client must send: every profile but `default` has one.

    It holds a ModelSet by NAME, never a resolver: choosing the model of a step and reading the files are the application's. It runs nothing.
    """
    name: ProfileName
    flow: Optional[FlowName] = None
    own_flow: Optional[Flow] = None
    token_hash: Optional[TokenHash] = None
    about: str = ""
    models: Optional[ModelChoice] = None
    tools: Optional[ToolLimit] = None
    inputs: InputNeeds = field(default_factory=InputNeeds)
    default_return: DefaultReturn = DefaultReturn.TEXT
    settings: ProfileSettings = field(default_factory=ProfileSettings)
    overrides: Mapping[str, StepOverride] = field(default_factory=dict)
    flows: Mapping[str, FlowOverride] = field(default_factory=dict)
    initial_state: Mapping[str, Any] = field(default_factory=dict)
    tested: Optional[TestedOn] = None

    def __post_init__(self) -> None:
        if (self.flow is None) == (self.own_flow is None):
            raise InvalidValue("a profile has `flow` or `steps`, not both and not neither")
        if self.own_flow is not None and self.own_flow.name.value != self.name.value:
            raise InvalidValue(f"the flow of a profile's own steps is named like the profile: {self.name.value!r}, not {self.own_flow.name.value!r}")
        if not self.name.is_default and self.token_hash is None:
            raise InvalidValue("token_sha256 must be the SHA-256 of the token, in 64 hex characters (every profile but `default` has one)")
        for step in self.overrides:
            StepName(step)
        for flow_name in self.flows:
            FlowName(flow_name)
        for state_field in self.initial_state:
            StateField(state_field)
        object.__setattr__(self, "overrides", dict(self.overrides))
        object.__setattr__(self, "flows", dict(self.flows))
        object.__setattr__(self, "initial_state", dict(self.initial_state))

    @property
    def flow_name(self) -> FlowName:
        """The name of the flow this profile runs: the flow file it names, or its own name when it lists its own steps."""
        return self.flow if self.flow is not None else FlowName(self.name.value)

    @property
    def has_own_steps(self) -> bool:
        return self.own_flow is not None

    @property
    def flow_change(self) -> Optional[FlowOverride]:
        """What this profile changes about the flow it runs (`flows.<that flow>`), if anything."""
        return self.flows.get(self.flow_name.value)

    def check_waiting_run(self, waiting_flow: str) -> None:
        """A run that asked the user a question is resumed by the next message of a profile that runs THE SAME flow (`dynamics` and `default` share one, so
        either can take the answer). Raises ProfileMismatch otherwise."""
        if waiting_flow != self.flow_name.value:
            raise ProfileMismatch(f"the run waiting for the user belongs to the flow {waiting_flow!r}, not to profile {self.name.value!r}")

    def compute_hash(self, flows: Mapping[str, Mapping[str, Any]], model_sets: Mapping[str, Mapping[str, Any]],
                     prompts: Mapping[str, PromptOverride]) -> ProfileHash:
        """The SHA-256 of the canonical JSON of what this profile is made of, the same algorithm as the old `AssembledProfile.profile_hash`:

        - its own file without the token hash and the `tested` note (with its `schema_version`, as the file has it);
        - the flow FILE it runs (`flows`: the files as read, by name), nothing when it lists its own steps;
        - the model set FILE it names (`model_sets`), nothing when its `models` is a list or not there;
        - the text of its prompt overrides, by step, sorted (`prompts`: the texts, read by the application).

        A model, a step, a tool or a prompt that changes changes the hash; a token does not.
        """
        own = {"schema_version": SCHEMA_VERSION, **self.to_dict()}
        set_name = self.models.set_name.value if self.models is not None and self.models.set_name is not None else None
        content = {
            "profile": {key: value for key, value in own.items() if key not in NOT_HASHED},
            "flow": flows.get(self.flow.value) if self.flow is not None else None,
            "model_set": model_sets.get(set_name) if set_name is not None else None,
            "prompts": {step: {"replace": override.replace, "append": override.append} for step, override in sorted(prompts.items())},
        }
        canonical = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
        return ProfileHash(hashlib.sha256(canonical.encode("utf-8")).hexdigest())

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], name: Optional[str] = None) -> "Profile":
        """A profile from a `profiles/<name>.json`. `schema_version` is the application's check. The name is `name` (the file's) and, when the file says
        another one inside, the file is refused."""
        if not isinstance(data, Mapping):
            raise InvalidValue("a profile must be an object")
        unknown = [key for key in data if key not in KNOWN_KEYS]
        if unknown:
            raise InvalidValue(f"unknown key {unknown[0]!r}. Keys: {', '.join(KNOWN_KEYS)}")
        inside = data.get("name")
        if name is not None and inside is not None and inside != name:
            raise InvalidValue(f"the file is called {name!r} but the name inside is {inside!r}")
        profile_name = ProfileName(name if name is not None else inside)

        flow, steps = data.get("flow"), data.get("steps")
        if (flow is None) == (steps is None):
            raise InvalidValue("a profile has `flow` or `steps`, not both and not neither")
        flow_name, own_flow = None, None
        if steps is None:
            for own in OWN_FLOW_KEYS:
                if own in data:
                    raise InvalidValue(f"{own} belongs to a profile that lists its own `steps`; the flow file {flow!r} says it for this profile")
            flow_name = FlowName(flow)
        else:
            own_flow = cls._own_flow(profile_name, data)

        about = data.get("about", "")
        if not isinstance(about, str):
            raise InvalidValue("about must be a text")
        for key in ("overrides", "flows", "initial_state"):
            if data.get(key) is not None and not isinstance(data[key], Mapping):
                raise InvalidValue(f"{key} must be an object")

        return cls(
            name=profile_name,
            flow=flow_name,
            own_flow=own_flow,
            token_hash=TokenHash(data["token_sha256"]) if data.get("token_sha256") is not None else None,
            about=about,
            models=ModelChoice.from_value(data["models"]) if data.get("models") is not None else None,
            tools=ToolLimit.from_value(data["tools"]) if data.get("tools") is not None else None,
            inputs=InputNeeds.from_dict(data.get("inputs")),
            default_return=DefaultReturn.of(data.get("default_return", DefaultReturn.TEXT.value)),
            settings=ProfileSettings.from_dict(data.get("settings")),
            overrides={step: StepOverride.from_dict(entry) for step, entry in (data.get("overrides") or {}).items()},
            flows={flow_key: FlowOverride.from_dict(entry) for flow_key, entry in (data.get("flows") or {}).items()},
            initial_state=dict(data.get("initial_state") or {}),
            tested=TestedOn(data["tested"]) if data.get("tested") is not None else None,
        )

    @staticmethod
    def _own_flow(name: ProfileName, data: Mapping[str, Any]) -> Flow:
        """The anonymous flow of a profile that lists its own steps: named like the profile; `result_from` is its last step unless the profile says another."""
        steps = data["steps"]
        if not isinstance(steps, list) or not steps:
            raise InvalidValue("steps must be a list of steps")
        refs = tuple(StepRef.from_entry(entry) for entry in steps)
        result_from = data.get("result_from")
        return Flow.from_dict({
            "name": name.value,
            "steps": steps,
            "result_from": result_from if result_from is not None else refs[-1].step.value,
            **{key: data[key] for key in ("on_pause", "on_resume") if key in data},
        })

    def to_dict(self) -> Dict[str, Any]:
        """The profile as its file has it (without `schema_version`). `tested` is always written (`null` when never run), as `scripts/run_profile.py`
        leaves it; a profile with its own steps always writes `result_from` and writes a step with no rules as just its name."""
        data: Dict[str, Any] = {"name": self.name.value}
        if self.about:
            data["about"] = self.about
        if self.token_hash is not None:
            data["token_sha256"] = self.token_hash.value
        if self.flow is not None:
            data["flow"] = self.flow.value
        else:
            own = self.own_flow.to_dict()
            data["steps"] = [entry["step"] if list(entry) == ["step"] else entry for entry in own["steps"]]      # a step with no rules is written as its name
            for key in ("on_pause", "on_resume"):
                if key in own:
                    data[key] = own[key]
            data["result_from"] = own["result_from"]
        if self.models is not None:
            data["models"] = self.models.to_value()
        if self.tools is not None:
            data["tools"] = self.tools.to_dict()
        if not self.inputs.is_empty:
            data["inputs"] = self.inputs.to_dict()
        if self.default_return is not DefaultReturn.TEXT:
            data["default_return"] = self.default_return.value
        if not self.settings.is_empty:
            data["settings"] = self.settings.to_dict()
        if self.overrides:
            data["overrides"] = {step: override.to_dict() for step, override in self.overrides.items()}
        if self.flows:
            data["flows"] = {flow_name: change.to_dict() for flow_name, change in self.flows.items()}
        if self.initial_state:
            data["initial_state"] = dict(self.initial_state)
        data["tested"] = self.tested.value if self.tested is not None else None
        return data
