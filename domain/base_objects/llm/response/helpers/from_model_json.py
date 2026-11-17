from dataclasses import replace
from typing import Any, Mapping, Optional, Union

from domain.base_objects.llm._shared.entities.tokens_usage import TokensUsage
from domain.base_objects.llm._shared.intent.intent import Intent
from domain.base_objects.llm.response.action.action import Action
from domain.base_objects.llm.response.constraints.constraints import Constraints
from domain.base_objects.llm.response.mcp_routing.mcp_routing import MCPRouting
from domain.base_objects.llm.response.missing_information.missing_information import MissingInformation
from domain.base_objects.llm.response.next_step.next_step import NextStep
from domain.base_objects.llm.response.response import Response
from domain.base_objects.llm.response.safety_and_validation.safety_and_validation import SafetyAndValidation
from domain.base_objects.llm.response.task_category.task_category import TaskCategory
from domain.base_objects.llm.response.user_goal.user_goal import UserGoal


def tokens_usage_of(usage: Mapping[str, Any]) -> TokensUsage:
    """The tokens a provider reported. KeyError when `prompt_tokens`, `completion_tokens` or `total_tokens` is missing."""
    return TokensUsage(usage["prompt_tokens"], usage["completion_tokens"], usage["total_tokens"])


def from_model_json(answer: Union[str, Mapping[str, Any]], usage: Mapping[str, Any]) -> Response:
    """A Response from what a model answered: its plain text, or its JSON object. Each part of the schema the object has is read; a part it
    does not have is None. `usage` needs `prompt_tokens`, `completion_tokens` and `total_tokens`.

    An action keeps at most MAX_SUBACTIONS subactions: the rest are dropped without a word (whoever calls this can compare the counts and
    say so). The domain does not log.
    """
    if isinstance(answer, str):
        return Response(tokens_usage=tokens_usage_of(usage), text=answer)

    return Response(
        intent=Intent.from_dict(answer["intent"]) if "intent" in answer else None,
        user_goal=UserGoal.from_dict(answer["user_goal"]) if "user_goal" in answer else None,
        mcp_routing=_mcp_routing_of(answer),
        task_category=TaskCategory.from_dict(answer["task_category"]) if "task_category" in answer else None,
        actions=[Action.from_dict(action) for action in answer["actions"]] if "actions" in answer else None,
        missing_information=_missing_information_of(answer),
        constraints=Constraints.from_dict(answer["constraints"]) if answer.get("constraints") is not None else None,
        safety_and_validation=SafetyAndValidation.from_dict(answer["safety_and_validation"]) if "safety_and_validation" in answer else None,
        next_step=NextStep.from_dict(answer["next_step"]) if "next_step" in answer else None,
        tokens_usage=tokens_usage_of(usage),
        raw=dict(answer),
    )


def from_sections(sections: Mapping[str, Any]) -> Response:
    """A Response from the parts a client sent back as `inputs`: read like a model's answer, with no usage and no raw text kept."""
    response = from_model_json(sections, {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0})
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
