from typing import Callable, List

from session_runtime.application.runtime.flow.answer_checker import AnswerChecker
from session_runtime.application.runtime.messages.messages import DECLINED_TEXT, STOPPED_TEXT
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_result import FlowResult
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from engine.domain.base_objects.flow.flow import Flow
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.check_verdict import CheckVerdict
from engine.domain.base_objects.flow.value_objects.hook_name import HookName
from engine.domain.base_objects.llm.request.message.message import Message


# Used by: `FlowBuilder`, `FlowRunner`; the tests also use it.
# Path: session_runtime/application/selector/flow_builder.py, session_runtime/application/runtime/flow/flow_runner.py
# Used for: The next message of the user while a run waits for an answer.
class ResumeHandler:
    """The next message of the user while a run waits for an answer. The checker says what it is: `stop` and `declined` end the run with a fixed sentence; `answered` adds
    the answer and runs again from the step that waited (now with it); `confirmed` confirms the plan and goes on AFTER the safety gate; anything else asks again and keeps
    waiting, with the same run."""

    _checker: AnswerChecker
    _flow: Flow

    def __init__(self, checker: AnswerChecker, flow: Flow) -> None:
        self._checker = checker
        self._flow = flow

    def resume(self, paused: PausedRun, message: str, history: List[Message], run_from: Callable[[
        int,
        FlowState,
    ], FlowResult]) -> FlowResult:
        """`run_from(step_index, state)` continues the flow (the flow runner's own)."""
        if self._flow.on_resume is not HookName.ANSWER_CHECKER:
            raise ConfigError(f"flow {self._flow.name.value!r} has no on_resume hook: it cannot be resumed")
        check = self._checker.check(paused, message)

        if check.verdict is CheckVerdict.STOP:
            return self._tag(
                FlowResult(STOPPED_TEXT, ended_early=True),
                paused.state,
            )
        if check.verdict is CheckVerdict.DECLINED:
            return self._tag(
                FlowResult(DECLINED_TEXT, ended_early=True),
                paused.state,
            )
        if check.verdict is CheckVerdict.ANSWERED:
            state = paused.state
            state.history = history
            state.add_answer(paused.question, check.answer or message)
            return run_from(
                paused.step_index,
                state,
            )                  # the step that waited runs again, now with the answer
        if check.verdict is CheckVerdict.CONFIRMED:
            state = paused.state
            state.history = history
            state.confirm()
            return run_from(
                paused.step_index + 1,
                state,
            )              # the plan was accepted: go on after the safety gate
        return self._tag(
            FlowResult(check.message, paused),
            paused.state,
        )   # not an answer: ask again, keep waiting

    def _tag(self, flow_result: FlowResult, state: FlowState) -> FlowResult:
        flow_result.flow = self._flow.name.value
        flow_result.state = state
        return flow_result
