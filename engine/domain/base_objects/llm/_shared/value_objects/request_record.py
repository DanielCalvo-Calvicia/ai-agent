from dataclasses import dataclass
from typing import Any, Dict, Optional

from engine.domain.base_objects.llm._shared.value_objects.cost import CostUsd


# Used by: `UsagePort`, `UsageReporterPort`, `UsageReport`, `MessageEnd`, `message_cost()`, `_label()`, `duration_by()`, `total_by()`, `UsageAdapter`,
# `LangfuseUsageReporter` and 9 more; the tests also use it.
# Path: engine/application/ports/inbound/usage_port.py, engine/application/ports/outbound/usage_reporter_port.py,
# engine/application/services/usage/usage_report.py, engine/domain/base_objects/llm/_shared/value_objects/message_end.py,
# engine/domain/operations/metrics/message_cost.py, engine/domain/operations/metrics/total_by.py,
# engine/infrastructure/inbound/session_runtime_link/routes/usage_adapter.py, engine/infrastructure/outbound/usage/langfuse.py and 8 more files
# Used for: Immutable snapshot of a single LLM call: who asked, which step and model, the tokens, the cost.
@dataclass(frozen=True)
class RequestRecord:
    """Immutable snapshot of a single LLM call: who asked, which step and model, the tokens, the cost.

    No record holds a token of a client, an `inputs` value, a tool argument or a tool answer.
    """
    request_id: str
    phase_id: int
    phase_name: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    action_id: Optional[str] = None
    profile: str = ""
    flow: str = ""
    client: str = ""
    profile_hash: str = ""            # SHA-256 (hex) of the assembled profile, without its token hash
    cost_usd: Optional[CostUsd] = None  # None: the model has no price in config/
    duration_ms: Optional[int] = None  # the wall time of the call of the step; None when nobody measured it

    def to_dict(self) -> Dict[str, Any]:
        return {
            "request_id":       self.request_id,
            "phase_id":         self.phase_id,
            "phase_name":       self.phase_name,
            "model":            self.model,
            "prompt_tokens":    self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens":     self.total_tokens,
            "action_id":        self.action_id,
            "profile":          self.profile,
            "flow":             self.flow,
            "step":             self.phase_name,
            "client":           self.client,
            "profile_hash":     self.profile_hash,
            "cost_usd":         float(self.cost_usd) if self.cost_usd is not None else None,
        }                                  # no duration_ms here: a summary is compared in tests and a time is never the same twice
