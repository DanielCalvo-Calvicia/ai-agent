from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional, Tuple

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.llm._shared.intent.intent import Intent
from domain.base_objects.mcp.value_objects.tool_limit import ToolLimit
from domain.base_objects.model_set.value_objects.fallback_list import FallbackList
from domain.base_objects.prompt.value_objects.prompt_ref import PromptRef
from domain.base_objects.step.value_objects.answer_pieces import AnswerPieces
from domain.base_objects.step.value_objects.format_name import FormatName
from domain.base_objects.step.value_objects.function_name import FunctionName
from domain.base_objects.step.value_objects.state_field import StateField
from domain.base_objects.step.value_objects.step_functions import StepFunctions
from domain.base_objects.step.value_objects.step_group import StepGroup
from domain.base_objects.step.value_objects.step_id import StepId
from domain.base_objects.step.value_objects.step_kind import StepKind
from domain.base_objects.step.value_objects.step_name import StepName
from domain.base_objects.step.value_objects.step_read import StepRead

# The keys of a `step_defs/*.json`. Another key is a typo and is refused.
KNOWN_KEYS = ("schema_version", "name", "about", "kind", "legacy_id", "group", "prompt", "answer", "reads", "writes", "write_always", "data",
              "tools", "default_models", "intent", "format_name", "for_each", "function", "functions")
FOR_EACH_ACTIONS = "actions"      # the only thing a step can be run once for each of


@dataclass(frozen=True)
class Step:
    """The DECLARATION of a step (a `step_defs/<name>.json`): what it is called, what runs it, what it reads from the state and writes back, and, for the
    steps that call a model, its prompt, its default models, the intent it sends and the shape of its answer.

    It runs nothing and calls nothing: how a step is built and run from it is the application's. Each kind has its own shape (`llm`, `llm_per_action`,
    `code`) and the declaration must have exactly that one: a code step has no model and no prompt, an LLM step has both.
    """
    name: StepName
    kind: StepKind
    id: StepId
    group: StepGroup
    reads: Tuple[StepRead, ...]
    writes: Tuple[StateField, ...]
    about: str = ""
    prompt: Optional[PromptRef] = None
    default_models: Optional[FallbackList] = None
    intent: Optional[Intent] = None
    format_name: Optional[FormatName] = None
    answer: Optional[AnswerPieces] = None
    for_each: Optional[StateField] = None
    function: Optional[FunctionName] = None
    functions: StepFunctions = field(default_factory=StepFunctions)
    write_always: bool = False                       # the step writes its fields even when its answer leaves them out
    tools: Optional[ToolLimit] = None                # the tools the step itself limits itself to
    data_reads: Tuple[str, ...] = ()                 # `data.reads`: reserved for the data policy; nothing reads it yet

    def __post_init__(self) -> None:
        object.__setattr__(self, "reads", tuple(self.reads))
        object.__setattr__(self, "writes", tuple(self.writes))
        keys = [read.key for read in self.reads]
        if len(set(keys)) != len(keys):
            raise InvalidValue(f"reads: a key is used twice: {keys}")
        written = [name.value for name in self.writes]
        if len(set(written)) != len(written):
            raise InvalidValue(f"writes: a field is listed twice: {written}")
        if not isinstance(self.write_always, bool):
            raise InvalidValue(f"write_always must be true or false, not {self.write_always!r}")
        if self.kind is StepKind.CODE:
            self._check_code()
        else:
            self._check_model_step()

    def _check_code(self) -> None:
        if self.function is None:
            raise InvalidValue("a code step must name its function")
        extras = [name for name, value in (("prompt", self.prompt), ("default_models", self.default_models), ("intent", self.intent),
                                           ("format_name", self.format_name), ("answer", self.answer), ("for_each", self.for_each)) if value is not None]
        if extras or not self.functions.is_empty():
            raise InvalidValue(f"a code step has no model and no prompt: remove {', '.join(extras + (['functions'] if not self.functions.is_empty() else []))}")

    def _check_model_step(self) -> None:
        missing = [name for name, value in (("prompt", self.prompt), ("default_models", self.default_models), ("intent", self.intent),
                                            ("format_name", self.format_name), ("answer", self.answer)) if value is None]
        if missing:
            raise InvalidValue(f"a step of kind {self.kind.value!r} needs {', '.join(missing)}")
        if self.function is not None:
            raise InvalidValue("`function` is for code steps; an LLM step names `functions` (input, apply, extra)")
        if self.prompt.file is None:
            raise InvalidValue('prompt must be {"file": "prompts/..."} (an inline text is not supported yet)')
        if self.kind is StepKind.LLM_PER_ACTION:
            if self.for_each is None or self.for_each.value != FOR_EACH_ACTIONS:
                raise InvalidValue('for_each must be "actions" for a step run once per action')
            if self.answer.schema_file is None:
                raise InvalidValue("answer.schema_file must be the actions schema file of schema/response/")
        elif self.for_each is not None:
            raise InvalidValue("for_each is for a step run once per action")

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], name: Optional[str] = None) -> "Step":
        """A step from a `step_defs/<name>.json`. `schema_version` is the application's check; the name is `name`, or the one in the file."""
        unknown = [key for key in data if key not in KNOWN_KEYS]
        if unknown:
            raise InvalidValue(f"unknown key {unknown[0]!r}. Keys: {', '.join(KNOWN_KEYS)}")
        for needed in ("kind", "legacy_id", "group", "reads", "writes"):
            if needed not in data:
                raise InvalidValue(f"a step declaration needs `{needed}`")
        reads, writes = data["reads"], data["writes"]
        if not isinstance(reads, list) or not isinstance(writes, list):
            raise InvalidValue("reads and writes must be lists")
        about = data.get("about", "")
        if not isinstance(about, str):
            raise InvalidValue("about must be a text")
        data_part = data.get("data")
        if data_part is not None:
            if not isinstance(data_part, Mapping) or set(data_part) - {"reads"}:
                raise InvalidValue("data must be an object with only `reads` (reserved for the data policy; nothing reads it yet)")
            data_reads = data_part.get("reads", [])
            if not isinstance(data_reads, list) or not all(isinstance(item, str) for item in data_reads):
                raise InvalidValue("data.reads must be a list of texts (reserved for the data policy; nothing reads it yet)")
        else:
            data_reads = []
        prompt = PromptRef.from_dict(data["prompt"]) if "prompt" in data else None
        return cls(
            name=StepName(name if name is not None else data.get("name")),
            kind=StepKind.of(data["kind"]),
            id=StepId(data["legacy_id"]),
            group=StepGroup.of(data["group"]),
            reads=tuple(StepRead.from_entry(entry) for entry in reads),
            writes=tuple(StateField(entry) for entry in writes),
            about=about,
            prompt=prompt,
            default_models=FallbackList.of(data["default_models"]) if "default_models" in data else None,
            intent=Intent.from_dict(data["intent"]) if "intent" in data else None,
            format_name=FormatName(data["format_name"]) if "format_name" in data else None,
            answer=AnswerPieces.from_dict(data["answer"]) if "answer" in data else None,
            for_each=StateField(data["for_each"]) if "for_each" in data else None,
            function=FunctionName(data["function"]) if "function" in data else None,
            functions=StepFunctions.from_dict(data["functions"]) if "functions" in data else StepFunctions(),
            write_always=data.get("write_always", False),
            tools=ToolLimit.of(data["tools"]) if "tools" in data else None,
            data_reads=tuple(data_reads),
        )

    def to_dict(self) -> Dict[str, Any]:
        """The declaration as a file has it (without `schema_version`), leaving out what it has not."""
        data: Dict[str, Any] = {"name": self.name.value}
        if self.about:
            data["about"] = self.about
        data["kind"] = self.kind.value
        data["legacy_id"] = self.id.value
        data["group"] = self.group.value
        if self.prompt is not None:
            data["prompt"] = {"file": self.prompt.file}
        if self.default_models is not None:
            data["default_models"] = self.default_models.ids()
        if self.intent is not None:
            data["intent"] = self.intent.to_dict()
        if self.format_name is not None:
            data["format_name"] = self.format_name.value
        if self.answer is not None:
            data["answer"] = self.answer.to_dict()
        data["reads"] = [read.to_entry() for read in self.reads]
        data["writes"] = [name.value for name in self.writes]
        if self.write_always:
            data["write_always"] = True
        if self.for_each is not None:
            data["for_each"] = self.for_each.value
        if self.function is not None:
            data["function"] = self.function.value
        if not self.functions.is_empty():
            data["functions"] = self.functions.to_dict()
        if self.tools is not None:
            data["tools"] = {"servers": sorted(self.tools.servers), "tools": sorted(self.tools.tools)}
        if self.data_reads:
            data["data"] = {"reads": list(self.data_reads)}
        return data
