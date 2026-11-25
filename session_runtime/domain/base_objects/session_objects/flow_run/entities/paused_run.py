from dataclasses import dataclass, field
from typing import List

from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind


# Used by: `AnswerChecker`, `FlowRunner`, `PauseMaker`, `ResumeHandler`, `ProfileRunner`, `AnswerCheckerPrompt`, `FlowResult`, `Pause`, `Session`,
# `PauseResolution`; the tests also use it.
# Path: session_runtime/application/runtime/flow/answer_checker.py, session_runtime/application/runtime/flow/flow_runner.py, session_runtime/application/runtime/flow/pause_maker.py,
# session_runtime/application/runtime/flow/resume_handler.py, session_runtime/application/runtime/profile/profile_runner.py, session_runtime/application/runtime/steps/runtime_prompts/answer_checker_prompt.py,
# session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_result.py, session_runtime/domain/base_objects/session_objects/session/value_objects/pause.py and 2 more files
# Used for: Everything needed to continue where a flow stopped to ask the user, without planning again: the state, the step that left the flow waiting, what was
# asked and the flow that asked (the next message resumes that one).
@dataclass
class PausedRun:
    """Everything needed to continue where a flow stopped to ask the user, without planning again: the state, the step that left the flow waiting,
    what was asked and the flow that asked (the next message resumes that one). It holds the user's words: never logged."""
    state: FlowState
    step_index: int                                      # the step that left the flow waiting
    kind: PauseKind                                      # information or a yes/no
    question: str                                        # what the user was told
    requested_items: List[str] = field(default_factory=list)
    flow: str = ""                                       # the flow that stopped
    snapshot_version: int = 0                            # the configuration snapshot its run began with, kept until the question is answered (0: not set)
