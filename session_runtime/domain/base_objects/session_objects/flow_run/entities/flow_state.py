from dataclasses import dataclass, field, fields
from typing import Any, Dict, List, Mapping, Optional, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm.request.message.message import Message
from session_runtime.domain.base_objects.default_response.action.action import Action
from session_runtime.domain.base_objects.default_response.constraints.constraints import Constraints
from session_runtime.domain.base_objects.default_response.helpers.strip_markup import strip_markup
from session_runtime.domain.base_objects.default_response.mcp_routing.mcp_routing import MCPRouting
from session_runtime.domain.base_objects.default_response.missing_information.missing_information import MissingInformation
from session_runtime.domain.base_objects.default_response.next_step.next_step import NextStep
from session_runtime.domain.base_objects.default_response.next_step.value_objects.next_step_status import NextStepStatus
from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.domain.base_objects.default_response.safety_and_validation.safety_and_validation import SafetyAndValidation
from session_runtime.domain.base_objects.default_response.task_category.task_category import TaskCategory
from session_runtime.domain.base_objects.default_response.user_goal.user_goal import UserGoal


# Used by: `Clarifier`, `FlowRunner`, `PauseMaker`, `ResumeHandler`, `StepAttempts`, `ActionExecutor`, `GestureBuilder`, `build_code_step()`, `McpAction`,
# `MotionValidator` and 32 more; the tests also use it.
# Path: session_runtime/application/runtime/flow/clarifier.py, session_runtime/application/runtime/flow/flow_runner.py,
# session_runtime/application/runtime/flow/pause_maker.py, session_runtime/application/runtime/flow/resume_handler.py,
# session_runtime/application/runtime/flow/step_attempts.py, session_runtime/application/runtime/steps/code/action_executor.py,
# session_runtime/application/runtime/steps/code/gesture_builder.py, session_runtime/application/runtime/steps/code/helpers/code_steps.py and 21 more files
# Used for: What the steps of a flow read and write while ONE message travels through it, with the rules that belong to it alone: take the parts of a response,
# give them back as one, confirm, ask whether the flow must pause, build the text ...
@dataclass
class FlowState:
    """What the steps of a flow read and write while ONE message travels through it, with the rules that belong to it alone: take the parts of a response, give
    them back as one, confirm, ask whether the flow must pause, build the text of the prompt, the reply.

    One field per part of the response (what the model decided so far), plus the user's message, the earlier turns of the session and what the user
    said when the flow stopped to ask. It is working data that the steps change, so it is not frozen. It holds the user's words: never logged.
    A rule that needs other objects too (which state a flow starts with, the result of a flow) is a function of `flow/helpers/`.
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

    # ---- the structured parts: the response a step wrote, and the response a run ends with ------------------------------------------------

    def load_from(self, response: Response) -> None:
        """Takes every structured part of a step's response (the triage starts the state this way)."""
        self.intent = response.intent
        self.user_goal = response.user_goal
        self.mcp_routing = response.mcp_routing
        self.task_category = response.task_category
        self.actions = response.actions
        self.missing_information = response.missing_information
        self.constraints = response.constraints
        self.safety_and_validation = response.safety_and_validation
        self.next_step = response.next_step

    def as_response(self) -> Response:
        """The structured parts of the run as one Response (the other side of `load_from`): what a session keeps of a request."""
        return Response(
            intent=self.intent,
            user_goal=self.user_goal,
            mcp_routing=self.mcp_routing,
            task_category=self.task_category,
            actions=self.actions,
            missing_information=self.missing_information,
            constraints=self.constraints,
            safety_and_validation=self.safety_and_validation,
            next_step=self.next_step,
        )

    def take_over(self, other: "FlowState") -> None:
        """Starts from what an earlier flow found out (the triage of the identification flow): every field the shared state has."""
        for shared in fields(FlowState):
            setattr(
                self,
                shared.name,
                getattr(other, shared.name),
            )

    # ---- the control flow: does the flow stop, retry or go on -----------------------------------------------------------------------------

    def needs_user_input(self) -> bool:
        """True when next_step signals the flow must pause for the user (`awaiting_user_input` or `awaiting_confirmation`).
        next_step is the authoritative control-flow object of a run."""
        return bool(self.next_step and self.next_step.status in (
            NextStepStatus.AWAITING_USER_INPUT,
            NextStepStatus.AWAITING_CONFIRMATION,
        ))

    def needs_confirmation(self) -> bool:
        """True when the flow waits for a yes or a no (next_step.status is `awaiting_confirmation`)."""
        return bool(self.next_step and self.next_step.status is NextStepStatus.AWAITING_CONFIRMATION)

    def next_step_says_retry(self) -> bool:
        """True when next_step.status is `retry` or `error`: the step asks to be run again."""
        return bool(self.next_step and self.next_step.status in (
            NextStepStatus.RETRY,
            NextStepStatus.ERROR,
        ))

    def requires_confirmation(self) -> bool:
        """True when the safety verdict says the user must agree before anything runs."""
        return bool(self.safety_and_validation and self.safety_and_validation.requires_confirmation.value)

    def confirm(self) -> None:
        """The user agreed: nothing needs confirmation any more and the flow can go on. What was sensitive stays sensitive; the next step is
        `proceed`, ready to execute, with nothing recommended, nothing blocking and nothing asked."""
        sensitive = bool(self.safety_and_validation and self.safety_and_validation.sensitive.value)
        self.safety_and_validation = SafetyAndValidation.of(sensitive, False)
        self.next_step = NextStep.of("proceed", True, "", "", [])

    # ---- what the user is asked and what a client hands over --------------------------------------------------------------------------------

    def items_to_ask(self) -> List[str]:
        """What the user is asked for when the flow stops: the questions of `next_step`, then what each action needs; when nothing was collected, the
        blocking reason of `next_step`, else its recommended action. Empty when there is nothing to ask."""
        items: List[str] = []
        if self.next_step is not None and self.next_step.requested_user_input is not None:
            items.extend(self.next_step.requested_user_input.values)
        for action in self.actions or []:
            if action.required_inputs is not None:
                items.extend(action.required_inputs.values)
        if not items and self.next_step is not None:
            if self.next_step.blocking_reason is not None:
                items = [self.next_step.blocking_reason.value]
            elif self.next_step.recommended_action is not None:
                items = [self.next_step.recommended_action.value]
        return items

    def take_inputs(self, values: Mapping[str, Any]) -> None:
        """Puts what a client handed over (already checked by the profile's `InputNeeds`) into the fields of this state. A name that is not a
        field of the state is refused: a client must never be able to set anything else."""
        names = {field_.name for field_ in fields(self)}
        unknown = [name for name in values if name not in names]
        if unknown:
            raise InvalidValue(f"{', '.join(unknown)} is not a field of the state of a flow.")
        for name, handed_over in values.items():
            setattr(self, name, handed_over)

    # ---- what the model is told and what the user hears ------------------------------------------------------------------------------------

    def history_as_dicts(self) -> List[Dict[str, str]]:
        """The earlier turns as the steps are told them: `{"role", "content"}`, oldest first."""
        return [message.to_dict() for message in self.history]

    def answers_as_dicts(self) -> List[Dict[str, str]]:
        """What the user said when the flow stopped to ask: `{"question", "answer"}`, oldest first."""
        return [{"question": question, "answer": answer} for question, answer in self.answers]

    def add_answer(self, question: str, answer: str) -> None:
        self.answers.append((question, answer))

    def message_with_history(self) -> str:
        """The user message with the earlier turns before it and the answers the user gave after it, as one text for the model."""
        text = self.message

        if self.history:
            turns = "\n".join(f"{message.role.value}: {message.content.value}" for message in self.history)
            text = f"Conversation so far:\n{turns}\n\nCurrent user message:\n{self.message}"

        if self.answers:
            given = "\n".join(f"- Asked: {question} Answer: {answer}" for question, answer in self.answers)
            text = f"{text}\n\nInformation the user gave when asked:\n{given}"

        return text

    def final_text(self) -> str:
        """The reply for the user: the agent response the last step wrote, with no stray markup (it is spoken aloud). Empty when no step wrote one. It never
        falls back to the expected outcome, which is what the user wants and not what the robot says."""
        if self.user_goal is not None:
            return strip_markup(self.user_goal.agent_response.value)
        return ""
