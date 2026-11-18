from dataclasses import dataclass, replace
from typing import Any, Dict, List, Mapping, Optional, Union

from domain.base_objects.llm._shared.entities.tokens_usage import TokensUsage
from domain.base_objects.llm._shared.intent.intent import Intent
from domain.base_objects.llm.response.action.action import Action
from domain.base_objects.llm.response.constraints.constraints import Constraints
from domain.base_objects.llm.response.mcp_routing.mcp_routing import MCPRouting
from domain.base_objects.llm.response.missing_information.missing_information import MissingInformation
from domain.base_objects.llm.response.next_step.next_step import NextStep
from domain.base_objects.llm.response.safety_and_validation.safety_and_validation import SafetyAndValidation
from domain.base_objects.llm.response.task_category.task_category import TaskCategory
from domain.base_objects.llm.response.user_goal.user_goal import UserGoal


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
        data: Dict[str, Any] = {}
        if self.intent is not None:
            data["intent"] = self.intent.to_dict()
        if self.user_goal is not None:
            data["user_goal"] = self.user_goal.to_dict()
        if self.task_category is not None:
            data["task_category"] = self.task_category.to_dict()
        if self.actions is not None:
            data["actions"] = [action.to_dict() for action in self.actions]
        if self.missing_information is not None:
            data["missing_information"] = [item.to_dict() for item in self.missing_information]
        if self.constraints is not None:
            data["constraints"] = self.constraints.to_dict()
        if self.safety_and_validation is not None:
            data["safety_and_validation"] = self.safety_and_validation.to_dict()
        if self.next_step is not None:
            data["next_step"] = self.next_step.to_dict()
        if self.mcp_routing is not None:
            data["mcp_routing"] = self.mcp_routing.to_dict()
        return data

    @classmethod
    def from_model_json(cls, answer: Union[str, Mapping[str, Any]], usage: Mapping[str, Any]) -> "Response":
        """A Response from what a model answered: its plain text, or its JSON object. Each part of the schema the object has is read; a part it
        does not have is None. `usage` needs `prompt_tokens`, `completion_tokens` and `total_tokens`.

        An action keeps at most MAX_SUBACTIONS subactions: the rest are dropped without a word (whoever calls this can compare the counts and
        say so). The domain does not log.
        """
        if isinstance(answer, str):
            return cls(tokens_usage=TokensUsage.from_usage(usage), text=answer)

        return cls(
            intent=Intent.from_dict(answer["intent"]) if "intent" in answer else None,
            user_goal=UserGoal.from_dict(answer["user_goal"]) if "user_goal" in answer else None,
            mcp_routing=_mcp_routing_of(answer),
            task_category=TaskCategory.from_dict(answer["task_category"]) if "task_category" in answer else None,
            actions=[Action.from_dict(action) for action in answer["actions"]] if "actions" in answer else None,
            missing_information=_missing_information_of(answer),
            constraints=Constraints.from_dict(answer["constraints"]) if answer.get("constraints") is not None else None,
            safety_and_validation=SafetyAndValidation.from_dict(answer["safety_and_validation"]) if "safety_and_validation" in answer else None,
            next_step=NextStep.from_dict(answer["next_step"]) if "next_step" in answer else None,
            tokens_usage=TokensUsage.from_usage(usage),
            raw=dict(answer),
        )

    @classmethod
    def from_sections(cls, sections: Mapping[str, Any]) -> "Response":
        """A Response from the parts a client sent back as `inputs`: read like a model's answer, with no usage and no raw text kept."""
        response = cls.from_model_json(sections, {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0})
        return replace(response, raw=None, tokens_usage=None)


def _mcp_routing_of(answer: Mapping[str, Any]) -> Optional[MCPRouting]:
    routing = answer.get("mcp_routing")
    return MCPRouting.from_dict(routing) if routing is not None and "required_servers" in routing else None


def _missing_information_of(answer: Mapping[str, Any]) -> Optional[list]:
    """The schema asks for a list (one entry per missing piece); a single object is accepted as a list of one; nothing at all is none."""
    info = answer.get("missing_information")
    if not info:
        return None
    entries = [info] if isinstance(info, Mapping) else info
    return [MissingInformation.from_dict(entry) for entry in entries]
