import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.flow.value_objects.flow_name import FlowName
from engine.domain.base_objects.flow.value_objects.step_ref import StepRef
from engine.domain.base_objects.mcp.value_objects.tool_limit import ToolLimit
from engine.domain.base_objects.model_set.value_objects.model_choice import ModelChoice
from engine.domain.base_objects.profile.errors.profile_mismatch import ProfileMismatch
from engine.domain.base_objects.profile.value_objects.default_return import DefaultReturn
from engine.domain.base_objects.profile.value_objects.flow_override import FlowOverride
from engine.domain.base_objects.profile.value_objects.input_needs import InputNeeds
from engine.domain.base_objects.profile.value_objects.profile_hash import ProfileHash
from engine.domain.base_objects.profile.value_objects.profile_name import ProfileName
from engine.domain.base_objects.profile.value_objects.profile_settings import ProfileSettings
from engine.domain.base_objects.profile.value_objects.step_override import StepOverride
from engine.domain.base_objects.profile.value_objects.tested_on import TestedOn
from engine.domain.base_objects.profile.value_objects.token_hash import TokenHash
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from engine.domain.base_objects.step.value_objects.state_field import StateField
from engine.domain.base_objects.step.value_objects.step_name import StepName

# The keys of a `profiles/*.json`. Another key is a typo and is refused.
KNOWN_KEYS = (
    "schema_version",
    "name",
    "about",
    "token_sha256",
    "token",
    "flow",
    "steps",
    "inputs",
    "default_return",
    "models",
    "tools",
    "settings",
    "overrides",
    "flows",
    "initial_state",
    "tested",
    "result_from",
    "on_pause",
    "on_resume",
)
OWN_FLOW_KEYS = (
    "result_from",
    "on_pause",
    "on_resume",
)      # what a profile that lists its own steps says about them, as a flow file does (T-08.10)
SCHEMA_VERSION = 1
NOT_HASHED = (
    "token_sha256",
    "token",
    "tested",
)      # the token is a check against a mistake and `tested` is a note: neither changes what a client gets


# Used by: `build_config_objects()`, `PromptReader`, `AgentConfiguration`, `ConfigObjects`, `check_profile_references()`, `DependentProblems`,
# `ProfileHashBook`, `FlowBuilder`, `ProfileGate`, `StateInputs` and 7 more; the tests also use it.
# Path: engine/application/assembly/helpers/build_config_objects.py, engine/application/services/files/prompt_reader.py,
# engine/domain/base_objects/agent_configuration/agent_configuration.py, engine/domain/base_objects/agent_configuration/value_objects/config_objects.py,
# engine/domain/operations/assembly/check_profile_references.py, engine/domain/operations/assembly/dependent_problems.py,
# engine/domain/operations/assembly/profile_hash_book.py, session_runtime/application/selector/flow_builder.py and 8 more files
# Used for: The DECLARATION of a profile (a `profiles/<name>.json`): what a client asks for.
@dataclass(frozen=True)
class Profile:
    """The DECLARATION of a profile (a `profiles/<name>.json`): what a client asks for. A request runs ONE profile.

    A profile runs one flow, either a flow file it names (`flow`) or its own steps written in the profile (`own_flow`, an anonymous flow named like the
    profile); never both. Around the flow it holds the models (`models`, a set name or a list), the tools it may reach (`tools`; nothing means no limit,
    an empty object means no tool at all), the inputs a client may send (`inputs`), what its answer carries by default (`default_return`) and the changes
    for one step (`overrides`) or one flow (`flows`). The token is the SHA-256 of what a client must send: every profile but `default` has one. A profile may also hold the token itself (`token`, a development convenience: the Dashboard shows it and the
    Testing page fills it in): it must be the one the hash was made from, so the file stays a check that the profile asked is the profile that runs.

    It holds a ModelSet by NAME, never a resolver: choosing the model of a step and reading the files are the application's. It runs nothing.
    """
    name: ProfileName
    flow: Optional[FlowName] = None
    own_flow: Optional[Flow] = None
    token_hash: Optional[TokenHash] = None
    token: Optional[str] = None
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
        if self.token is not None:
            if not isinstance(self.token, str) or not self.token:
                raise InvalidValue("token must be a non-empty text (the one whose SHA-256 is token_sha256)")
            if self.token_hash is None or not self.token_hash.matches(self.token):
                raise InvalidValue("token is not the token that token_sha256 is the SHA-256 of")
        for step in self.overrides:
            StepName(step)
        for flow_name in self.flows:
            FlowName(flow_name)
        for state_field in self.initial_state:
            StateField(state_field)
        object.__setattr__(
            self,
            "overrides",
            dict(self.overrides),
        )
        object.__setattr__(
            self,
            "flows",
            dict(self.flows),
        )
        object.__setattr__(
            self,
            "initial_state",
            dict(self.initial_state),
        )

    @property
    def flow_name(self) -> FlowName:
        """The name of the flow this profile runs: the flow file it names, or its own name when it lists its own steps."""
        if self.flow is not None:
            return self.flow
        return FlowName(self.name.value)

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
        set_name = None
        if self.models is not None and self.models.set_name is not None:
            set_name = self.models.set_name.value
        hashed_profile = {}
        for key, own_value in own.items():
            if key not in NOT_HASHED:
                hashed_profile[key] = own_value
        flow_file = None
        if self.flow is not None:
            flow_file = flows.get(self.flow.value)
        model_set_file = None
        if set_name is not None:
            model_set_file = model_sets.get(set_name)
        prompt_texts = {}
        for step, override in sorted(prompts.items()):
            prompt_texts[step] = {"replace": override.replace, "append": override.append}
        content = {
            "profile": hashed_profile,
            "flow": flow_file,
            "model_set": model_set_file,
            "prompts": prompt_texts,
        }
        canonical = json.dumps(
            content,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            default=str,
        )
        return ProfileHash(hashlib.sha256(canonical.encode("utf-8")).hexdigest())

    @classmethod
    def from_dict(cls, profile_data: Mapping[str, Any], name: Optional[str] = None) -> "Profile":
        """A profile from a `profiles/<name>.json`. `schema_version` is the application's check. The name is `name` (the file's) and, when the file says
        another one inside, the file is refused."""
        if not isinstance(profile_data, Mapping):
            raise InvalidValue("a profile must be an object")
        unknown = [key for key in profile_data if key not in KNOWN_KEYS]
        if unknown:
            raise InvalidValue(f"unknown key {unknown[0]!r}. Keys: {', '.join(KNOWN_KEYS)}")
        inside = profile_data.get("name")
        if name is not None and inside is not None and inside != name:
            raise InvalidValue(f"the file is called {name!r} but the name inside is {inside!r}")
        if name is not None:
            profile_name = ProfileName(name)
        else:
            profile_name = ProfileName(inside)

        flow, steps = profile_data.get("flow"), profile_data.get("steps")
        if (flow is None) == (steps is None):
            raise InvalidValue("a profile has `flow` or `steps`, not both and not neither")
        flow_name, own_flow = None, None
        if steps is None:
            for own in OWN_FLOW_KEYS:
                if own in profile_data:
                    raise InvalidValue(f"{own} belongs to a profile that lists its own `steps`; the flow file {flow!r} says it for this profile")
            flow_name = FlowName(flow)
        else:
            own_flow = cls._own_flow(profile_name, profile_data)

        about = profile_data.get("about", "")
        if not isinstance(about, str):
            raise InvalidValue("about must be a text")
        for key in ("overrides", "flows", "initial_state"):
            if profile_data.get(key) is not None and not isinstance(profile_data[key], Mapping):
                raise InvalidValue(f"{key} must be an object")

        token_hash = None
        if profile_data.get("token_sha256") is not None:
            token_hash = TokenHash(profile_data["token_sha256"])
        token = profile_data.get("token")
        if token is not None and not isinstance(token, str):
            raise InvalidValue("token must be a text")
        models = None
        if profile_data.get("models") is not None:
            models = ModelChoice.from_value(profile_data["models"])
        tools = None
        if profile_data.get("tools") is not None:
            tools = ToolLimit.from_value(profile_data["tools"])
        tested = None
        if profile_data.get("tested") is not None:
            tested = TestedOn(profile_data["tested"])
        overrides = {}
        for step, entry in (profile_data.get("overrides") or {}).items():
            overrides[step] = StepOverride.from_dict(entry)
        flow_changes = {}
        for flow_key, entry in (profile_data.get("flows") or {}).items():
            flow_changes[flow_key] = FlowOverride.from_dict(entry)

        return cls(
            name=profile_name,
            flow=flow_name,
            own_flow=own_flow,
            token_hash=token_hash,
            token=token,
            about=about,
            models=models,
            tools=tools,
            inputs=InputNeeds.from_dict(profile_data.get("inputs")),
            default_return=DefaultReturn.of(profile_data.get(
                "default_return",
                DefaultReturn.TEXT.value,
            )),
            settings=ProfileSettings.from_dict(profile_data.get("settings")),
            overrides=overrides,
            flows=flow_changes,
            initial_state=dict(profile_data.get("initial_state") or {}),
            tested=tested,
        )

    @staticmethod
    def _own_flow(name: ProfileName, profile_data: Mapping[str, Any]) -> Flow:
        """The anonymous flow of a profile that lists its own steps: named like the profile; `result_from` is its last step unless the profile says another."""
        steps = profile_data["steps"]
        if not isinstance(steps, list) or not steps:
            raise InvalidValue("steps must be a list of steps")
        refs = tuple(StepRef.from_entry(entry) for entry in steps)
        result_from = profile_data.get("result_from")
        if result_from is None:
            result_from = refs[-1].step.value
        flow_data = {
            "name": name.value,
            "steps": steps,
            "result_from": result_from,
        }
        for key in ("on_pause", "on_resume"):
            if key in profile_data:
                flow_data[key] = profile_data[key]
        return Flow.from_dict(flow_data)

    def to_dict(self) -> Dict[str, Any]:
        """The profile as its file has it (without `schema_version`). `tested` is always written (`null` when never run), as `scripts/run_profile.py`
        leaves it; a profile with its own steps always writes `result_from` and writes a step with no rules as just its name."""
        profile_data: Dict[str, Any] = {"name": self.name.value}
        if self.about:
            profile_data["about"] = self.about
        if self.token_hash is not None:
            profile_data["token_sha256"] = self.token_hash.value
        if self.token is not None:
            profile_data["token"] = self.token
        if self.flow is not None:
            profile_data["flow"] = self.flow.value
        else:
            own = self.own_flow.to_dict()
            written_steps = []
            for entry in own["steps"]:
                if list(entry) == ["step"]:
                    written_steps.append(entry["step"])      # a step with no rules is written as its name
                else:
                    written_steps.append(entry)
            profile_data["steps"] = written_steps
            for key in ("on_pause", "on_resume"):
                if key in own:
                    profile_data[key] = own[key]
            profile_data["result_from"] = own["result_from"]
        if self.models is not None:
            profile_data["models"] = self.models.to_value()
        if self.tools is not None:
            profile_data["tools"] = self.tools.to_dict()
        if not self.inputs.is_empty:
            profile_data["inputs"] = self.inputs.to_dict()
        if self.default_return is not DefaultReturn.TEXT:
            profile_data["default_return"] = self.default_return.value
        if not self.settings.is_empty:
            profile_data["settings"] = self.settings.to_dict()
        if self.overrides:
            profile_data["overrides"] = {step: override.to_dict() for step, override in self.overrides.items()}
        if self.flows:
            profile_data["flows"] = {flow_name: change.to_dict() for flow_name, change in self.flows.items()}
        if self.initial_state:
            profile_data["initial_state"] = dict(self.initial_state)
        if self.tested is not None:
            profile_data["tested"] = self.tested.value
        else:
            profile_data["tested"] = None
        return profile_data
