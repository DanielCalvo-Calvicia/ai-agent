from dataclasses import dataclass
from typing import Dict


# Used by: `total_by()`, `MessageMetrics`, `MessageService`, `ended_event_data()`; the tests also use it.
# Path: engine/domain/operations/metrics/total_by.py, session_runtime/application/runtime/metrics/message_metrics.py,
# session_runtime/application/runtime/session/message_service.py, session_runtime/application/runtime/trace/helpers/message_events.py
# Used for: Accumulated token counts plus a request counter.
@dataclass
class TokenCount:
    """Accumulated token counts plus a request counter."""
    prompt: int = 0
    completion: int = 0
    total: int = 0
    requests: int = 0

    def add(self, prompt: int, completion: int, total: int) -> None:
        self.prompt += prompt
        self.completion += completion
        self.total += total
        self.requests += 1

    def to_dict(self) -> Dict[str, int]:
        return {
            "prompt": self.prompt,
            "completion": self.completion,
            "total": self.total,
            "requests": self.requests,
        }
