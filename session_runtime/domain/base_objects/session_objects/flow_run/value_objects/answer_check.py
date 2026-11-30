from dataclasses import dataclass
from typing import Any, Mapping

from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.check_verdict import CheckVerdict
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind

FALLBACK_MESSAGE = "I did not understand your reply. Could you answer my question, or tell me to stop?"


# Used by: `AnswerChecker`; the tests also use it.
# Path: session_runtime/application/runtime/flow/answer_checker.py
# Used for: The verdict on a reply to a question the assistant asked: what it is, the answer it holds (for `answered`) and what to say when it is not one.
@dataclass(frozen=True)
class Check:
    """The verdict on a reply to a question the assistant asked: what it is, the answer it holds (for `answered`) and what to say when it is not one.

    The user's words may be in it: never logged.
    """
    verdict: CheckVerdict
    answer: str = ""
    message: str = ""

    @classmethod
    def from_model(cls, raw: Mapping[str, Any]) -> "Check":
        """From what the model answered (`verdict`, `answer`, `message_to_user`). A verdict that is not one of the five is a reply that does not answer."""
        try:
            verdict = CheckVerdict.of(str(raw.get("verdict", "")))
        except ValueError:
            verdict = CheckVerdict.NOT_ANSWERED
        return cls(
            verdict,
            str(raw.get("answer", "") or ""),
            str(raw.get("message_to_user", "") or ""),
        )

    def fitted_to(self, kind: PauseKind) -> "Check":
        """The closest verdict that fits the kind of question that was asked: a yes to a question for information is the answer, an answer to a
        question for a yes or a no is a yes, and a no only means something to the second kind. Anything else is a reply that does not answer."""
        confirmation = kind is PauseKind.CONFIRMATION
        if self.verdict is CheckVerdict.STOP:
            return self
        if self.verdict in (CheckVerdict.ANSWERED, CheckVerdict.CONFIRMED):
            if confirmation:
                return Check(CheckVerdict.CONFIRMED)
            return Check(CheckVerdict.ANSWERED, answer=self.answer)
        if self.verdict is CheckVerdict.DECLINED and confirmation:
            return self
        return Check(CheckVerdict.NOT_ANSWERED, message=self.message or FALLBACK_MESSAGE)
