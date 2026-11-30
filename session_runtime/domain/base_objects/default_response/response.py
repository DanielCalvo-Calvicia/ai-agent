from dataclasses import dataclass, replace
from typing import Any, Dict, List, Mapping, Optional, Union

from engine.domain.base_objects.llm._shared.value_objects.tokens_usage import TokensUsage
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from session_runtime.domain.base_objects.default_response.action.action import Action
from session_runtime.domain.base_objects.default_response.constraints.constraints import Constraints
from session_runtime.domain.base_objects.default_response.mcp_routing.mcp_routing import MCPRouting
from session_runtime.domain.base_objects.default_response.missing_information.missing_information import MissingInformation
from session_runtime.domain.base_objects.default_response.next_step.next_step import NextStep
from session_runtime.domain.base_objects.default_response.safety_and_validation.safety_and_validation import SafetyAndValidation
from session_runtime.domain.base_objects.default_response.task_category.task_category import TaskCategory
from session_runtime.domain.base_objects.default_response.user_goal.user_goal import UserGoal


# Used by: `default_response_of()`, `CallRecorder`, `RecordingModelCaller`, `StepCaller`, `reported_output_text()`, `ModelAnswer`, `ParsedAnswer`,
# `StateInputs`, `FlowResult`, `FlowState` and 8 more; the tests also use it.
# Path: session_runtime/application/mappers/outbound/model/default_response_mapper.py, session_runtime/application/runtime/llm/call_recorder.py,
# session_runtime/application/runtime/llm/recording_model_caller.py, session_runtime/application/runtime/llm/step_caller.py,
# session_runtime/application/runtime/metrics/helpers/reported_texts.py, session_runtime/application/runtime/model/model_answer.py,
# session_runtime/application/runtime/model/parsed_answer.py, session_runtime/application/selector/state_inputs.py and 10 more files
# Used for: What one LLM call answered, one field per property of the schema (`schema/response/general/full.schema.json`).
@dataclass(frozen=True)
class Response:
    """What one LLM call answered, one field per property of the schema (`schema/response/general/full.schema.json`).

    A field is None when the step did not ask for that part of the answer: each step answers with a few of them. `text` is the answer
    of a call with no structure, `raw` the JSON object the model answered (for the steps whose answer has no type of its own).
    The user's words may be in it: it is never logged.
    """
    intent: Optional[Intent] = None
    user_goal: Optional[UserGoal] = None
    mcp_routing: Optional[MCPRouting] = None
    task_category: Optional[TaskCategory] = None
    actions: Optional[List[Action]] = None
    missing_information: Optional[List[MissingInformation]] = None
    constraints: Optional[Constraints] = None
    safety_and_validation: Optional[SafetyAndValidation] = None
    next_step: Optional[NextStep] = None
    tokens_usage: Optional[TokensUsage] = None
    text: Optional[str] = None
    raw: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """The parts of the schema this response has, as the schema writes them (the usage, the text and the raw answer are not part of it)."""
        response_dict: Dict[str, Any] = {}
        if self.intent is not None:
            response_dict["intent"] = self.intent.to_dict()
        if self.user_goal is not None:
            response_dict["user_goal"] = self.user_goal.to_dict()
        if self.task_category is not None:
            response_dict["task_category"] = self.task_category.to_dict()
        if self.actions is not None:
            response_dict["actions"] = [action.to_dict() for action in self.actions]
        if self.missing_information is not None:
            response_dict["missing_information"] = [missing.to_dict() for missing in self.missing_information]
        if self.constraints is not None:
            response_dict["constraints"] = self.constraints.to_dict()
        if self.safety_and_validation is not None:
            response_dict["safety_and_validation"] = self.safety_and_validation.to_dict()
        if self.next_step is not None:
            response_dict["next_step"] = self.next_step.to_dict()
        if self.mcp_routing is not None:
            response_dict["mcp_routing"] = self.mcp_routing.to_dict()
        return response_dict

    @classmethod
    def from_model_json(cls, answer: Union[str, Mapping[str, Any]], usage: Mapping[str, Any]) -> "Response":
        """A Response from what a model answered: its plain text, or its JSON object. Each part of the schema the object has is read; a part it
        does not have is None. `usage` needs `prompt_tokens`, `completion_tokens` and `total_tokens`.

        An action keeps at most MAX_SUBACTIONS subactions: the rest are dropped without a word (whoever calls this can compare the counts and
        say so). The domain does not log.
        """
        if isinstance(answer, str):
            return cls(
                tokens_usage=TokensUsage.from_usage(usage),
                text=answer,
            )

        intent = None
        if "intent" in answer:
            intent = Intent.from_dict(answer["intent"])

        user_goal = None
        if "user_goal" in answer:
            user_goal = UserGoal.from_dict(answer["user_goal"])

        task_category = None
        if "task_category" in answer:
            task_category = TaskCategory.from_dict(answer["task_category"])

        actions = None
        if "actions" in answer:
            actions = []
            for action_dict in answer["actions"]:
                actions.append(Action.from_dict(action_dict))

        constraints = None
        if answer.get("constraints") is not None:
            constraints = Constraints.from_dict(answer["constraints"])

        safety_and_validation = None
        if "safety_and_validation" in answer:
            safety_and_validation = SafetyAndValidation.from_dict(answer["safety_and_validation"])

        next_step = None
        if "next_step" in answer:
            next_step = NextStep.from_dict(answer["next_step"])

        return cls(
            intent=intent,
            user_goal=user_goal,
            mcp_routing=_mcp_routing_of(answer),
            task_category=task_category,
            actions=actions,
            missing_information=_missing_information_of(answer),
            constraints=constraints,
            safety_and_validation=safety_and_validation,
            next_step=next_step,
            tokens_usage=TokensUsage.from_usage(usage),
            raw=dict(answer),
        )

    @classmethod
    def from_sections(cls, sections: Mapping[str, Any]) -> "Response":
        """A Response from the parts a client sent back as `inputs`: read like a model's answer, with no usage and no raw text kept."""
        response = cls.from_model_json(
            sections,
            {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
        )
        return replace(response, raw=None, tokens_usage=None)


def _mcp_routing_of(answer: Mapping[str, Any]) -> Optional[MCPRouting]:
    routing = answer.get("mcp_routing")
    if routing is not None and "required_servers" in routing:
        return MCPRouting.from_dict(routing)
    return None


def _missing_information_of(answer: Mapping[str, Any]) -> Optional[list]:
    """The schema asks for a list (one entry per missing piece); a single object is accepted as a list of one; nothing at all is none."""
    missing_answer = answer.get("missing_information")
    if not missing_answer:
        return None
    if isinstance(missing_answer, Mapping):
        entries = [missing_answer]
    else:
        entries = missing_answer
    return [MissingInformation.from_dict(entry) for entry in entries]
