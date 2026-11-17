from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from domain.base_objects.llm._shared.intent.intent import Intent
from domain.base_objects.llm.request.message.message import Message
from domain.base_objects.llm.response.action.action import Action
from domain.base_objects.llm.response.constraints.constraints import Constraints
from domain.base_objects.llm.response.mcp_routing.mcp_routing import MCPRouting
from domain.base_objects.llm.response.missing_information.missing_information import MissingInformation
from domain.base_objects.llm.response.next_step.next_step import NextStep
from domain.base_objects.llm.response.safety_and_validation.safety_and_validation import SafetyAndValidation
from domain.base_objects.llm.response.task_category.task_category import TaskCategory
from domain.base_objects.llm.response.user_goal.user_goal import UserGoal


@dataclass
class FlowState:
    """What the steps of a flow read and write while ONE message travels through it. DATA ONLY: the rules about it (load a response, confirm, ask whether
    it must pause, build the text of the prompt, the reply) are the functions of `flow/helpers/`.

    One field per part of the response (what the model decided so far), plus the user's message, the earlier turns of the session and what the user
    said when the flow stopped to ask. It is working data that the steps change, so it is not frozen. It holds the user's words: never logged.
    """
    message: str
    intent: Optional[Intent] = None
    user_goal: Optional[UserGoal] = None
    mcp_routing: Optional[MCPRouting] = None
    task_category: Optional[TaskCategory] = None
    actions: Optional[List[Action]] = None
    missing_information: Optional[List[MissingInformation]] = None
    constraints: Optional[Constraints] = None
    safety_and_validation: Optional[SafetyAndValidation] = None
    next_step: Optional[NextStep] = None
    history: List[Message] = field(default_factory=list)                 # earlier turns of the session, oldest first
    answers: List[Tuple[str, str]] = field(default_factory=list)         # (question, answer) of the user when the flow stopped to ask, oldest first
