from abc import ABC, abstractmethod


# Used by: `FallbackCaller`, `ModelCaller`, `RetryingCaller`, `TracingModelObserver`.
# Path: session_runtime/application/runtime/model/fallback_caller.py, session_runtime/application/runtime/model/model_caller.py,
# session_runtime/application/runtime/model/retrying_caller.py, session_runtime/application/runtime/trace/tracing_model_observer.py
# Used for: What the code that asks a model tells whoever watches the call (the trace, ADR-023): a try that failed and will be repeated, and a fallback model
# that was tried.
class ModelCallObserverPort(ABC):
    """What the code that asks a model tells whoever watches the call (the trace, ADR-023): a try that failed and will be repeated, and a fallback model that was tried. The callers
    of a model know nothing of the trace; they call this when they have one and never depend on what it does."""

    @abstractmethod
    def retrying(self, model_id: str, attempt: int, error_type: str, failure_kind: str) -> None:
        """The `attempt`-th try of a model failed with that error and the model will be asked again."""
        raise NotImplementedError

    @abstractmethod
    def fell_back(self, chosen_model_id: str, fallback_model_id: str, failed: bool, error_type: str) -> None:
        """The chosen model was out of capacity and a fallback model was tried; `failed` says whether the fallback model failed too (and with which error)."""
        raise NotImplementedError
